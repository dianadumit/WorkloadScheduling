import time
import matplotlib.pyplot as plt

P_IDLE = 50 #consum idle (W)
P_MAX = 200 #cosnum maxim
P_OFF = 0

E_START = 20 #cost pornire

def finalize_servers(servers):
    for server in servers:
        if server.start_time is None:
            continue

        if server.end_time is None:
            if server.vms:
                server.end_time = max(vm.end for vm in server.vms)
            else:
                continue
    for server in servers:
        if server.last_update_time is None or server.end_time is None:
            continue

        delta = server.end_time - server.last_update_time
        active = any(vm.end > server.last_update_time for vm in server.vms)
        if active:
            server.total_active_time += delta
        elif server.is_on:
            server.total_idle_time += delta

        server.last_update_time = server.end_time

def total_active_time(servers):
    finalize_servers(servers)
    total_active_time = 0
    for server in servers:
        if server.start_time is None or server.end_time is None:
            continue

        total_active_time += server.end_time - server.start_time
    return total_active_time

def compute_energy(servers):
    finalize_servers(servers)
    total_energy = 0

    for server in servers:
        if server.start_time is None or server.end_time is None:
            continue

        active_time = server.total_active_time
        idle_time = server.total_idle_time

        total_time = active_time + idle_time
        if total_time == 0:
            continue

        used_cores = sum(vm.cores * vm.duration for vm in server.vms)
        total_capacity = server.total_cores * total_time
        if total_capacity > 0:
            utilization = used_cores / total_capacity
        else:
            utilization = 0

        power_active = P_IDLE + utilization * (P_MAX - P_IDLE)
        energy = (power_active * active_time + P_IDLE * idle_time + server.start_count * E_START)
        total_energy += energy

    return total_energy

def avg_utilization(servers):
    finalize_servers(servers)

    total_utilization = 0
    count = 0

    for server in servers:
        if not server.vms:
            continue

        server_duration = server.end_time - server.start_time
        used_cores = sum(vm.cores * vm.duration for vm in server.vms)
        capacity = server.total_cores * server_duration
        utilization = used_cores / capacity if capacity > 0 else 0

        total_utilization += utilization
        count += 1

    return total_utilization / count if count else 0


