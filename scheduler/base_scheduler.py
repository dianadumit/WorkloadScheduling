from core.server import Server

class BaseScheduler:

    def __init__(self):
        self.servers = []

    def create_server(self, vm, current_time):
        s = Server(len(self.servers) + 1)
        s.add_vm(vm, current_time)
        self.servers.append(s)
        return s
