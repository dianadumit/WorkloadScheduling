P_IDLE = 50    # Wați
P_MAX = 200    # Wați
E_START = 0.1  # kWh ≈ costul unui boot de server (~5 minute la 1200W)

def compute_energy(servers):
    total_energy = 0
    # DEBUG breakdown
    e_idle = 0
    e_active = 0
    e_start = 0
    n_starts = 0

    for s in servers:
        prev_state = None
        for interval in s.timeline:
            state = interval["state"]
            start = interval["start"]
            end = interval["end"]
            duration_hours = (end - start) * 24

            if duration_hours <= 0:
                continue

            if prev_state != "active" and state == "active":
                total_energy += E_START
                e_start += E_START
                n_starts += 1

            if state == "idle":
                add = (P_IDLE * duration_hours) / 1000
                total_energy += add
                e_idle += add

            elif state == "active":
                used_cores = 0
                for vm in s.all_vms:
                    overlap_start = max(start, vm.start)
                    overlap_end = min(end, vm.end)
                    if overlap_end > overlap_start:
                        used_cores += vm.cores * (overlap_end - overlap_start)
                capacity = s.total_cores * (end - start)
                utilization = used_cores / capacity if capacity > 0 else 0
                power = P_IDLE + utilization * (P_MAX - P_IDLE)
                add = (power * duration_hours) / 1000
                total_energy += add
                e_active += add

            prev_state = state

    print(f"    [ENERGY] idle={e_idle:.1f} active={e_active:.1f} starts={e_start:.1f} (n={n_starts}) total={total_energy:.1f}")
    return total_energy