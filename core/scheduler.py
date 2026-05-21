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

    def cleanup(self, current_time):
        active_servers = []
        for server in self.servers:
            server.update_time(current_time)
            server.remove_finished(current_time)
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

    def shutdown_idle_servers(self, current_time, idle_threshold = 0.2, load_threshold = 0.5):
        active_servers = [s for s in self.servers if s.is_on]

        if not active_servers:
            return

        avg_load = sum(s.compute_load(current_time) for s in active_servers) / len(active_servers)

        for server in self.servers:
            if not server.is_on:
                continue

            if server.vms:
                continue

            if server.last_active_time is None:
                continue

            idle_time = current_time - server.last_active_time

            if idle_time > idle_threshold and avg_load < load_threshold and len([s for s in self.servers if s.is_on]) > 1:
                server.is_on = False


    def schedule_lifetimefit(self, vm):
        self.cleanup(vm.start)

        self.shutdown_idle_servers(vm.start)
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

        for server in self.servers:
            if not server.is_on:
                server.is_on = True
                server.start_count += 1
                server.add_vm(vm)
                server.last_active_time = None
                server.last_update_time = vm.start
                return server

        return self.create_server(vm)
