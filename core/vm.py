class VM:
    def __init__(self, vm_id, start, end, cores,memory):
        self.vm_id = vm_id
        self.start = start
        self.end = end
        self.duration = end-start
        self.cores = cores
        self.memory = memory
