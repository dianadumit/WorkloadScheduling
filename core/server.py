def overlap(vm1, vm2):
    return not (vm1.end <= vm2.start or vm2.end <= vm1.start)

class Server:
    def __init__(self, server_id, total_cores = 4, total_memory = 16):
        self.server_id = server_id
        self.total_cores = total_cores
        self.total_memory = total_memory
        self.vms = []
        self.start_time = None
        self.end_time = None
        self.state = "idle"
        self.last_state_change = None
        self.timeline = []
        self.all_vms = []

    def can_host(self, vm):
        current_cores = 0
        current_memory = 0

        for existing_vm in self.vms:
            if overlap(vm, existing_vm):
                current_cores += existing_vm.cores
                current_memory += existing_vm.memory

        result = (current_cores + vm.cores <= self.total_cores and
                  current_memory + vm.memory <= self.total_memory)

        return result

    def add_vm(self, vm, current_time):
        if self.start_time is None:
            self.start_time = current_time
            self.last_state_change = current_time
        if self.state == "idle":
            self.change_state("active", current_time)
        self.vms.append(vm)
        self.all_vms.append(vm)

    def remove_vm(self, vm, current_time):
        if vm in self.vms:
            self.vms.remove(vm)

        if not self.vms:
            self.change_state("idle", current_time)

    def free_at(self):
        if not self.vms:
            return 0
        return max(vm.end for vm in self.vms)

    def compute_load(self, current_time):
        used_cores = 0
        used_memory = 0

        for vm in self.vms:
            if vm.start <= current_time < vm.end:
                used_cores += vm.cores
                used_memory += vm.memory

        cpu_load = used_cores / self.total_cores if self.total_cores > 0 else 0
        mem_load = used_memory / self.total_memory if self.total_memory > 0 else 0

        return max(cpu_load, mem_load)

    def change_state(self, new_state, current_time):
        if self.state == new_state:
            return
        if self.last_state_change is not None:
            self.timeline.append({
                "state": self.state,
                "start": self.last_state_change,
                "end": current_time
            })

        self.state = new_state
        self.last_state_change = current_time

    def close(self, current_time):
        self.timeline.append({
            "state": self.state,
            "start": self.last_state_change,
            "end": current_time
        })

        self.end_time = current_time