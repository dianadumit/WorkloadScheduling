from core.server import Server

class BestFitScheduler:
    def __init__(self):
        self.servers = []

    def create_server(self, vm, current_time):
        s = Server(len(self.servers) + 1)
        s.add_vm(vm, current_time)
        self.servers.append(s)
        return s

    def schedule(self, vm, current_time):
        best = None
        min_remaining = float("inf")

        for s in self.servers:
            if s.can_host(vm):
                used = sum(v.cores for v in s.vms if v.end > vm.start)
                remaining = s.total_cores - (used + vm.cores)

                if remaining < min_remaining:
                    min_remaining = remaining
                    best = s

        if best:
            best.add_vm(vm, current_time)
            return best

        return self.create_server(vm, current_time)