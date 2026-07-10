from scheduler.idle_shutdown_base_scheduler import Idle_Shutdown_Base_Scheduler
from core.server import Server

class LifetimeClassFitScheduler(Idle_Shutdown_Base_Scheduler):

    def __init__(self, classifier):
        super().__init__()
        self.classifier = classifier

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