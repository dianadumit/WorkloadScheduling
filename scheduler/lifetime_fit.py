from core.server import Server

class LifetimeFitScheduler:
    def __init__(self):
        self.servers = []

    def compute_global_load(self, current_time):
        active_servers = [s for s in self.servers if s.state == "active"]

        if not active_servers:
            return 0

        total = sum(s.compute_load(current_time) for s in active_servers)

        return total / len(active_servers)

    def shutdown_idle(self, current_time, idle_threshold=0.014, load_threshold=0.5):
        global_load = self.compute_global_load(current_time)

        #print(f"[SHUTDOWN_IDLE called] t={current_time:.4f} servers={[(s.server_id, s.state) for s in self.servers]}")

        for s in self.servers:
            if len([s for s in self.servers if s.state != "off"]) <= 1:
                continue
            if s.state != "idle":
                continue

            idle_time = current_time - s.last_state_change
            #print(f"  [IDLE SERVER] server={s.server_id} idle_time={idle_time:.4f} global_load={global_load:.4f}")

            if idle_time > idle_threshold and global_load < load_threshold:
                #print(f"  [SHUTDOWN] server={s.server_id}")
                s.change_state("off", current_time)

    def create_server(self, vm, current_time):
        s = Server(len(self.servers) + 1)
        s.add_vm(vm, current_time)
        self.servers.append(s)
        return s

    def schedule(self, vm, current_time):
        #self.shutdown_idle(vm.start)

        best = None
        min_diff = float("inf")

        for s in self.servers:
            if s.state == "off":
                continue

            if not s.can_host(vm):
                continue

            if s.vms:
                end = max(v.end for v in s.vms)
                diff = abs(vm.end - end)
            else:
                diff = float("inf")

            if diff < min_diff:
                min_diff = diff
                best = s

        if best:
            best.add_vm(vm, current_time)
            return best

        for s in self.servers:
            if s.state == "off":
                s.change_state("active", current_time)
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, current_time)