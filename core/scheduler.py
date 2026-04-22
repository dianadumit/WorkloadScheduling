import random
from core.models import Server

class Scheduler:
    def __init__(self):
        self.servers = []
        # aici tinem lista de servere active


    def create_server(self, vm):
        new_server = Server(server_id=len(self.servers) + 1)
        new_server.add_vm(vm)
        self.servers.append(new_server)
        return new_server

    def cleanup(self, current_time):
        for server in self.servers:
            server.remove_finished(current_time)

# first fit
    def schedule_firstfit(self, vm):
        self.cleanup(vm.start)

        for server in self.servers:
            if server.can_host(vm):
                server.add_vm(vm)
                return server
        return self.create_server(vm)

#best fit
    def schedule_bestfit(self, vm):
        self.cleanup(vm.start)

        best_server = None
        min_remaining = float('inf')

        for server in self.servers:
            if server.can_host(vm):
                used = sum(svm.cores for svm in server.vms if svm.end > vm.start)
                remaining = server.total_cores - (used + vm.cores)

                if remaining < min_remaining:
                    min_remaining = remaining
                    best_server = server

        if best_server:
            best_server.add_vm(vm)
            return best_server

        return self.create_server(vm)

#random fit
    def schedule_randomfit(self, vm):
        self.cleanup(vm.start)
        random.shuffle(self.servers)
        for server in self.servers:
            if server.can_host(vm):
                server.add_vm(vm)
                return server

        return self.create_server(vm)


#poate ff descreasing si bf decreasing
