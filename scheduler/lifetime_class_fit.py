from core.server import Server

class LifetimeClassFitScheduler:
    def __init__(self, classifier):
        self.servers = []
        self.classifier = classifier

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

    def create_server(self, vm, vm_class, current_time):
        s = Server(len(self.servers) + 1)
        s.vm_class = vm_class
        s.add_vm(vm, current_time)
        self.servers.append(s)
        return s

    def schedule(self, vm, current_time):
        vm_class = self.classifier.classify(vm)

        for s in self.servers:
            if s.state == "off":
                continue
            if getattr(s, "vm_class", None) != vm_class:
                continue
            if s.can_host(vm):
                s.add_vm(vm, current_time)
                return s

        for s in self.servers:
            if s.state == "off":
                s.vm_class = vm_class
                s.change_state("active", current_time)
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, vm_class, current_time)