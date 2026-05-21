import random
from core.server import Server

class RandomFitScheduler:
    def __init__(self):
        self.servers = []

    def create_server(self, vm, current_time):
        s = Server(len(self.servers) + 1)
        s.add_vm(vm, current_time)
        self.servers.append(s)
        return s

    def schedule(self, vm, current_time):
        random.shuffle(self.servers)

        for s in self.servers:
            if s.can_host(vm):
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, current_time)