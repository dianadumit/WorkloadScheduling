import time
import matplotlib.pyplot as plt

def finalize_servers(servers):
    for server in servers:
        if server.start_time is None:
            continue

        if server.end_time is None:
            if server.vms:
                server.end_time = max(vm.end for vm in server.vms)
            else:
                continue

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

        server_duration = server.end_time - server.start_time
        if not server.vms:
            utilization = 0
        else:
            used_cores = sum(vm.cores * vm.duration for vm in server.vms)
            total_capacity = server.total_cores * server_duration
            if total_capacity > 0:
                utilization = used_cores / total_capacity
            else:
                utilization = 0

            # to be discussed
            power = 1 + utilization
            total_energy += (power * server_duration)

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


