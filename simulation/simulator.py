class Simulator:
    def __init__(self, scheduler):
        self.scheduler = scheduler
        self.events = []
        self.current_time = 0

    def build_events(self, vms):
        for vm in vms:
            self.events.append((vm.start, "start", vm))
            self.events.append((vm.end, "end", vm))

        self.events.sort(key=lambda x: (x[0], 0 if x[1] == "end" else 1))

    def run(self, vms):
        self.build_events(vms)

        for time, event_type, vm in self.events:
            self.current_time = time

            # NOU: dă batch-ului șansa să închidă fereastra dacă a expirat
            if hasattr(self.scheduler, 'flush_due'):
                self.scheduler.flush_due(self.current_time)

            if event_type == "end":
                self.handle_end(vm)
            else:
                self.handle_start(vm)

        # NOU: plasează ultimul lot rămas în buffer la finalul simulării
        if hasattr(self.scheduler, 'flush_all'):
            self.scheduler.flush_all(self.current_time)

        for s in self.scheduler.servers:
            s.close(self.current_time)

        return self.scheduler.servers

    def handle_start(self, vm):
        self.scheduler.schedule(vm, self.current_time)

    def handle_end(self, vm):
        for s in self.scheduler.servers:
            if vm in s.vms:
                s.remove_vm(vm, self.current_time)
                break
        if hasattr(self.scheduler, 'shutdown_idle'):
            self.scheduler.shutdown_idle(self.current_time)