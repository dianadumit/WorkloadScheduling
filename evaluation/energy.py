P_IDLE = 50
P_MAX = 200
E_START = 20

P_IDLE = 50
P_MAX = 200

def compute_energy(servers):
    total_energy = 0

    for s in servers:
        prev_state = None

        for interval in s.timeline:
            state = interval["state"]
            start = interval["start"]
            end = interval["end"]
            duration = end - start

            if duration <= 0:
                continue
            if prev_state == "off" and state == "active":
                total_energy += E_START
            if state == "idle":
                total_energy += P_IDLE * duration
            elif state == "active":

                used_cores = 0

                for vm in s.vms:
                    overlap_start = max(start, vm.start)
                    overlap_end = min(end, vm.end)

                    if overlap_end > overlap_start:
                        used_cores += vm.cores * (overlap_end - overlap_start)

                capacity = s.total_cores * duration
                utilization = used_cores / capacity if capacity > 0 else 0

                power = P_IDLE + utilization * (P_MAX - P_IDLE)

                total_energy += power * duration
            elif state == "off":
                total_energy += 0

            prev_state = state

    return total_energy