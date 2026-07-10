from scheduler.idle_shutdown_base_scheduler import IdleShutdownBaseScheduler
from config import BATCH_WINDOW

class BatchBestFitDecreasingScheduler(IdleShutdownBaseScheduler):
    def __init__(self, window=BATCH_WINDOW):
        super().__init__()
        self.window = window
        self.buffer = []
        self.window_start = None

    def place_one(self, vm, current_time):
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

        for s in self.servers:
            if s.state == "off":
                s.change_state("active", current_time)
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, current_time)

    def place_batch(self, current_time):
        if not self.buffer:
            return
        self.buffer.sort(key=lambda vm: vm.cores + vm.memory, reverse=True)
        for vm in self.buffer:
            server = self.place_one(vm, current_time)
            if server is not None and vm.end <= current_time:
                server.remove_vm(vm, current_time)
        self.buffer = []

    def schedule(self, vm, current_time):
        if self.window_start is None:
            self.window_start = current_time
        self.buffer.append(vm)

    def flush_due(self, current_time):
        if self.window_start is None:
            return
        while current_time - self.window_start >= self.window and self.buffer:
            self.place_batch(self.window_start + self.window)
            self.window_start = self.window_start + self.window

    def flush_all(self, current_time):
        self.place_batch(current_time)
        self.window_start = None