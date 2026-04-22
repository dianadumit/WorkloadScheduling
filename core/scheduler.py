from core.models import Server

class Scheduler:
    def __init__(self):
        self.servers = []
        # aici tinem lista de servere active


# first fit
    def schedule(self, vm):
        for server in self.servers:
            server.remove_finished(vm.start)
        for server in self.servers:
            if server.can_host(vm):
                server.add_vm(vm)
                return server

            #daca nu gasim server disponibil, cream un server nou
        new_server = Server(server_id=len(self.servers) + 1)
        new_server.add_vm(vm)
        self.servers.append(new_server)
        return new_server


