import random
from core.models import Server


def duration_threshold(vm_duration):
    if (vm_duration <= 1.085):  # p90
        return 0.2
    elif vm_duration <= 9.25:
        return 2.0
    else:
        return vm_duration * 0.2


class Scheduler:
    def __init__(self):
        self.servers = []
        # aici tinem lista de servere active

    def create_server(self, vm):
        new_server = Server(server_id=len(self.servers) + 1)
        new_server.add_vm(vm)
        self.servers.append(new_server)
        return new_server

    def cleanup(self, current_time, remove_empty=False):
        active_servers = []
        for server in self.servers:
            server.remove_finished(current_time)

            if server.vms:
                active_servers.append(server)
            else:
                if not remove_empty:
                    active_servers.append(server)
        self.servers = active_servers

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

#co-termination scheduling

    def schedule_lifetimefit(self, vm):
        self.cleanup(vm.start,remove_empty=True)

        best_server = None
        min_diff = float('inf')

        for server in self.servers:
            if not server.can_host(vm):
                continue

            server_end = max(max_vm.end for max_vm in server.vms)
            end_diff = abs(vm.end - server_end)

            #used = sum(svm.cores for svm in server.vms if svm.end > vm.start)
            #remaining_after = server.total_cores - (used + vm.cores)

            # score = (
            #         1.0 * end_diff +
            #         0.1 * remaining_after
            # )

            if end_diff < min_diff:
                min_diff = end_diff
                best_server = server

        if best_server:
            best_server.add_vm(vm)
            return best_server

        return self.create_server(vm)

#trb implementata partea de shut down de servere