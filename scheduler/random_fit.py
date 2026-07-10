import random
from scheduler.base_scheduler import BaseScheduler

class RandomFitScheduler(BaseScheduler):

    def schedule(self, vm, current_time):
        random.seed(42)
        random.shuffle(self.servers)

        for s in self.servers:
            if s.can_host(vm):
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, current_time)