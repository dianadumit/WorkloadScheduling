from core.server import Server

class FirstFitShutdownScheduler:
    def __init__(self):
        self.servers = []

    def compute_global_load(self, current_time):
        active_servers = [s for s in self.servers if s.state == "active"]
        if not active_servers:
            return 0
        total = sum(s.compute_load(current_time) for s in active_servers)
        return total / len(active_servers)

    def shutdown_idle(self, current_time, idle_threshold=0.014, load_threshold=0.5):
        global_load = self.compute_global_load(current_time)

        for s in self.servers:
            if len([s for s in self.servers if s.state != "off"]) <= 1:
                continue
            if s.state != "idle":
                continue

            idle_time = current_time - s.last_state_change
            if idle_time > idle_threshold and global_load < load_threshold:
                s.change_state("off", current_time)

    def create_server(self, vm, current_time):
        s = Server(len(self.servers) + 1)
        s.add_vm(vm, current_time)
        self.servers.append(s)
        return s

    def schedule(self, vm, current_time):
        # First Fit: primul server activ care încape, FĂRĂ grupare după end_time
        for s in self.servers:
            if s.state == "off":
                continue
            if s.can_host(vm):
                s.add_vm(vm, current_time)
                return s

        # Refolosește un server off
        for s in self.servers:
            if s.state == "off":
                s.change_state("active", current_time)
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, current_time)