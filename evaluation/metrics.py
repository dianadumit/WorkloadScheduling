def total_active_time(servers):
    total = 0
    for s in servers:
        for interval in s.timeline:
            if interval["state"] == "active":
                total += (interval["end"] - interval["start"])
    return total


def avg_temporal_utilization(servers):
    total_util = 0
    count = 0

    for s in servers:
        active_time = 0
        on_time = 0

        for interval in s.timeline:
            if interval["state"] == "off":
                continue
            duration = interval["end"] - interval["start"]
            on_time += duration
            if interval["state"] == "active":
                active_time += duration

        if on_time > 0:
            total_util += (active_time / on_time)
            count += 1

    return total_util / count if count else 0


def avg_resource_utilization(servers):
    total_util = 0
    count = 0

    for s in servers:
        weighted_util = 0
        total_active = 0

        for interval in s.timeline:
            if interval["state"] != "active":
                continue

            start = interval["start"]
            end = interval["end"]
            duration = end - start

            used_cores = 0
            for vm in s.all_vms:
                overlap_start = max(start, vm.start)
                overlap_end = min(end, vm.end)
                if overlap_end > overlap_start:
                    used_cores += vm.cores * (overlap_end - overlap_start)

            capacity = s.total_cores * duration
            if capacity > 0:
                weighted_util += used_cores
                total_active += capacity

        if total_active > 0:
            total_util += weighted_util / total_active
            count += 1

    return total_util / count if count else 0


def count_servers_by_state(servers):
    total = len(servers)
    shutdown = sum(1 for s in servers if any(i["state"] == "off" for i in s.timeline))
    return total, shutdown