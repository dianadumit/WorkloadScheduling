def total_active_time(servers):
    total = 0

    for s in servers:
        for interval in s.timeline:
            if interval["state"] == "active":
                total += (interval["end"] - interval["start"])

    return total

def avg_utilization(servers):
    total_util = 0
    count = 0

    for s in servers:
        active_time = 0
        total_time = 0

        for interval in s.timeline:
            duration = interval["end"] - interval["start"]
            total_time += duration

            if interval["state"] == "active":
                active_time += duration

        if total_time > 0:
            total_util += (active_time / total_time)
            count += 1

    return total_util / count if count else 0

def count_active_servers(servers):
    return sum(1 for s in servers if s.start_time is not None)