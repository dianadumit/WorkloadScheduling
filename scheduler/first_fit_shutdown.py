from scheduler.idle_shutdown_base_scheduler import IdleShutdownBaseScheduler

class FirstFitShutdownScheduler(IdleShutdownBaseScheduler):

    def schedule(self, vm, current_time):
        for s in self.servers:
            if s.state == "off":
                continue
            if s.can_host(vm):
                s.add_vm(vm, current_time)
                return s

        for s in self.servers:
            if s.state == "off":
                s.change_state("active", current_time)
                s.add_vm(vm, current_time)
                return s

        return self.create_server(vm, current_time)