from scheduler.base_scheduler import BaseScheduler

class FirstFitScheduler(BaseScheduler):

    def schedule(self, vm, current_time):
        for s in self.servers:
            if s.can_host(vm):
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, current_time)