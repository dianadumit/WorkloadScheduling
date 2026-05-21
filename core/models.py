# aici am modelele instantelor pe care le folosesc:

class VM:
    def __init__(self, vm_id, start, end, cores,memory):
        self.vm_id = vm_id
        self.start = start
        self.end = end
        self.duration = end-start
        self.cores = cores
        self.memory = memory

def overlap(vm1, vm2):
    return not (vm1.end <= vm2.start or vm2.end <= vm1.start)

class Server:
    def __init__(self, server_id, total_cores = 16, total_memory = 642):
        self.server_id = server_id
        self.total_cores = total_cores
        self.total_memory = total_memory
        self.vms = []
        self.start_time = None
        self.end_time = None
        self.is_on = True
        self.last_active_time = None
        self.start_count = 1
        self.last_update_time = None
        self.total_active_time = 0
        self.total_idle_time = 0

#metode de functionalitate:

#can host --> verifica daca vm incape pe server

    def can_host(self, vm):
        current_cores = 0
        current_memory = 0

        for existing_vm in self.vms:
            if overlap(vm, existing_vm):
                current_cores += existing_vm.cores
                current_memory += existing_vm.memory

        return (current_cores + vm.cores <= self.total_cores and
                current_memory + vm.memory <= self.total_memory
                )

#adauga vm in lista si creste nr de cores
    def add_vm(self, vm):
        if not self.vms and self.start_time is None:
            self.start_time = vm.start

        if not self.is_on:
            self.is_on = True
        self.vms.append(vm)

    def remove_finished(self,current_time):
        before = len(self.vms)

        self.vms = [vm for vm in self.vms if vm.end > current_time]

        if before > 0 and not self.vms:
            self.last_active_time = current_time

#zice cand serverul devine liber
    def free_at(self):
        if not self.vms:
            return 0
        return max(vm.end for vm in self.vms)

    def avg_duration(self):
        if not self.vms:
            return 0
        return sum(vm.duration for vm in self.vms)/len(self.vms)

    def compute_load(self, current_time):
        current_cores = 0
        current_memory = 0

        for vm in self.vms:
            if vm.end > current_time:
                current_cores += vm.cores
                current_memory += vm.memory

        cpu_load = current_cores / self.total_cores
        memory_load = current_memory / self.total_memory
        return max(cpu_load, memory_load)

    def update_time(self, current_time):
        if self.last_update_time is None:
            self.last_update_time = current_time
            return

        delta = current_time - self.last_update_time
        if self.vms:
            self.total_active_time += delta
        elif self.is_on:
            self.total_idle_time += delta

        self.last_update_time = current_time
