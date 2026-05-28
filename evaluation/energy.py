P_IDLE = 50    # Wați
P_MAX = 200    # Wați
E_START = 0.1  # kWh ≈ costul unui boot de server (~5 minute la 1200W)

def compute_energy(servers):
    total_energy = 0

    for s in servers:
        #print(f"Server {s.server_id} timeline states: {[i['state'] for i in s.timeline]}")
        prev_state = None

        for interval in s.timeline:
            state = interval["state"]
            start = interval["start"]
            end = interval["end"]
            duration_hours = (end - start) * 24  # ← zile → ore

            if duration_hours <= 0:
                continue

            if prev_state != "active" and state == "active":
                #print(f"  [E_START] server reactivat, prev={prev_state}, state={state}")
                total_energy += E_START  # kWh

            if state == "idle":
                total_energy += (P_IDLE * duration_hours) / 1000  # → kWh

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
                total_energy += (power * duration_hours) / 1000  # → kWh

            prev_state = state

    return total_energy  # în kWh