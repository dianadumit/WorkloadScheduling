# aici am modelele instantelor pe care le folosesc:

class VM:
    def __init__(self, vm_id, start, end, cores):
        self.vm_id = vm_id
        self.start = start
        self.end = end
        self.duration = end-start
        self.cores = cores

def overlap(vm1, vm2):
    return not (vm1.end <= vm2.start or vm2.end <= vm1.start)

class Server:
    def __init__(self, server_id, total_cores = 32):
        self.server_id = server_id
        self.total_cores = total_cores
        self.vms = []
        self.start_time = None
        self.end_time = None

#metode de functionalitate:

#can host --> verifica daca vm incape pe server

    def can_host(self, vm):
        current_cores = 0

        for existing_vm in self.vms:
            if overlap(vm, existing_vm):
                current_cores += existing_vm.cores

        return current_cores + vm.cores <= self.total_cores

#adauga vm in lista si creste nr de cores
    def add_vm(self, vm):
        if not self.vms:
            self.start_time = vm.start
        self.vms.append(vm)
        #self.used_cores += vm.cores

    def remove_finished(self,current_time):
        self.vms = [vm for vm in self.vms if vm.end > current_time]
        if not self.vms and self.start_time is not None:
            self.end_time = current_time

#zice cand serverul devine liber
    def free_at(self):
        if not self.vms:
            return 0
        return max(vm.end for vm in self.vms)

    def avg_duration(self):
        if not self.vms:
            return 0
        return sum(vm.duration for vm in self.vms)/len(self.vms)

