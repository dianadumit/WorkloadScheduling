from scheduler.idle_shutdown_base_scheduler import Idle_Shutdown_Base_Scheduler

class LifetimeFitScheduler(Idle_Shutdown_Base_Scheduler):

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