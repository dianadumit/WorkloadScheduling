from data.database import Database
from scheduler.first_fit import FirstFitScheduler
from scheduler.first_fit_shutdown import FirstFitShutdownScheduler
from scheduler.best_fit import BestFitScheduler
from scheduler.random_fit import RandomFitScheduler
from scheduler.lifetime_fit import LifetimeFitScheduler
from evaluation.metrics import total_active_time, avg_temporal_utilization, avg_resource_utilization, count_servers_by_state
from evaluation.energy import compute_energy
from simulation.simulator import Simulator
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

def run_algorithm(name, scheduler_class, vms):
    scheduler = scheduler_class()
    sim = Simulator(scheduler)
    servers = sim.run(vms)

    total, shutdown = count_servers_by_state(servers)

    result = {
        "name": name,
        "servers_created": total,
        "servers_shutdown": shutdown,
        "active_time": total_active_time(servers),
        "energy": compute_energy(servers),
        "temporal_util": avg_temporal_utilization(servers),
        "resource_util": avg_resource_utilization(servers),
    }

    return result

def main():
    db = Database("../data/raw/packing_trace_zone_a_v1.sqlite")
    compute_percentiles(db)
    vms = db.load_vms(limit=5000)
    algorithms = [
        ("First Fit", FirstFitScheduler),
        ("Best Fit", BestFitScheduler),
        ("Random Fit", RandomFitScheduler),
        ("First Fit + Shutdown", FirstFitShutdownScheduler),
        ("Lifetime Fit", LifetimeFitScheduler)
    ]

    results = []
    for name, scheduler_class in algorithms:
        result = run_algorithm(name, scheduler_class, vms)
        results.append(result)

    print("\n---- RESULTS ----")
    for r in results:
        print(f"\n{r['name']}")
        print(f"Servers created:  {r['servers_created']}")
        print(f"Servers shutdown: {r['servers_shutdown']}")
        print(f"Active time:      {r['active_time']:.2f}")
        print(f"Energy:           {r['energy']:.2f}")
        print(f"Temporal Util:    {r['temporal_util']:.4f}")
        print(f"Resource Util:    {r['resource_util']:.4f}")

if __name__ == "__main__":
    main()