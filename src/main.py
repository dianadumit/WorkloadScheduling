from core.database import Database
from core.scheduler import Scheduler
from evaluation import total_active_time, compute_energy, avg_utilization, finalize_servers
import numpy as np


def compute_percentiles(db):
    cursor = db.connection.cursor()

    cursor.execute("""
        SELECT endtime - starttime AS duration
        FROM vm
        WHERE endtime IS NOT NULL
        ORDER BY RANDOM()
        LIMIT 100000
    """)

    rows = cursor.fetchall()
    durations = [row["duration"] for row in rows if row["duration"] is not None]

    durations = np.array(durations)

    p50 = np.percentile(durations, 50)
    p75 = np.percentile(durations, 75)
    p90 = np.percentile(durations, 90)

    print("\n---- PERCENTILES ----")
    print(f"P50: {p50:.4f}")
    print(f"P75: {p75:.4f}")
    print(f"P90: {p90:.4f}")

    return p50, p75, p90

def run_algorithm(name, method, vms):
    scheduler = Scheduler()

    for vm in vms:
        server = getattr(scheduler,method)(vm)

    finalize_servers(scheduler.servers)

    result = {
        "name":name,
        "servers": len(scheduler.servers),
        "active_time": total_active_time(scheduler.servers),
        "energy": compute_energy(scheduler.servers),
        "utilization": avg_utilization(scheduler.servers),
    }
    return result


def main():
    db = Database("../data/raw/packing_trace_zone_a_v1.sqlite")
    p50, p75, p90 = compute_percentiles(db)
    vms = db.load_vms(limit=10000)

    algorithms = [
        ("First Fit", "schedule_firstfit"),
        ("Best Fit", "schedule_bestfit"),
        ("Random Fit", "schedule_randomfit"),
        ("Lifetime Fit", "schedule_lifetimefit")
    ]

    results = []
    for name, method in algorithms:
       result = run_algorithm(name, method, vms)
       results.append(result)

    print("---- RESULTS ----")
    for r in results:
        print(f"\n{r['name']}")
        print(f"Servers: {r['servers']}")
        print(f"Active time: {r['active_time']:.2f}")
        print(f"Energy: {r['energy']:.2f}")
        print(f"Utilization: {r['utilization']:.4f}")

if __name__ == "__main__":
    main()