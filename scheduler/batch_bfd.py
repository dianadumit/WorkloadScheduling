from core.server import Server


class BatchBestFitDecreasingScheduler:
    def __init__(self, window=0.05):
        self.servers = []
        self.window = window          # window length, in fractional days
        self.buffer = []              # VMs waiting to be placed
        self.window_start = None      # start time of the current window

    # ---- energy / shutdown policy (identical to the other schedulers) ----

    def compute_global_load(self, current_time):
        active = [s for s in self.servers if s.state == "active"]
        if not active:
            return 0
        return sum(s.compute_load(current_time) for s in active) / len(active)

    def shutdown_idle(self, current_time, idle_threshold=0.014, load_threshold=0.5):
        global_load = self.compute_global_load(current_time)
        for s in self.servers:
            if len([x for x in self.servers if x.state != "off"]) <= 1:
                continue
            if s.state != "idle":
                continue
            idle_time = current_time - s.last_state_change
            if idle_time > idle_threshold and global_load < load_threshold:
                s.change_state("off", current_time)

    # ---- placement helpers ----

    def create_server(self, vm, current_time):
        s = Server(len(self.servers) + 1)
        s.add_vm(vm, current_time)
        self.servers.append(s)
        return s

    def place_one(self, vm, current_time):
        """Best Fit: choose the feasible server with the least leftover room."""
        best_server = None
        best_leftover = None

        for s in self.servers:
            if s.state == "off":
                continue
            if not s.can_host(vm):
                continue

            used_cores = 0
            used_memory = 0
            for existing in s.vms:
                used_cores += existing.cores
                used_memory += existing.memory
            leftover = (s.total_cores - used_cores - vm.cores) + \
                       (s.total_memory - used_memory - vm.memory)

            if best_leftover is None or leftover < best_leftover:
                best_leftover = leftover
                best_server = s

        if best_server is not None:
            best_server.add_vm(vm, current_time)
            return best_server

        # no active server fits: reuse an off server, else create a new one
        for s in self.servers:
            if s.state == "off":
                s.change_state("active", current_time)
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, current_time)

    def place_batch(self, current_time):
        """Sort the buffered VMs by decreasing size and place them with Best Fit."""
        if not self.buffer:
            return
        # decreasing size: largest resource footprint first
        self.buffer.sort(key=lambda vm: vm.cores + vm.memory, reverse=True)
        for vm in self.buffer:
            self.place_one(vm, current_time)
        self.buffer = []

    # ---- simulator interface ----

    def schedule(self, vm, current_time):
        """Called on every arrival. Buffers the VM for the current window."""
        if self.window_start is None:
            self.window_start = current_time
        self.buffer.append(vm)

    def flush_due(self, current_time):
        """Hook: if the current window has closed, place its batch."""
        if self.window_start is None:
            return
        # place every window that has fully elapsed before current_time
        while current_time - self.window_start >= self.window and self.buffer:
            self.place_batch(self.window_start + self.window)
            self.window_start = self.window_start + self.window

    def flush_all(self, current_time):
        """Hook: place whatever remains in the buffer at end of simulation."""
        self.place_batch(current_time)
        self.window_start = None