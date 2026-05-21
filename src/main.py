from data.database import Database
from scheduler.first_fit import FirstFitScheduler
from scheduler.best_fit import BestFitScheduler
from scheduler.random_fit import RandomFitScheduler
from scheduler.lifetime_fit import LifetimeFitScheduler
from evaluation.metrics import total_active_time, avg_utilization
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

    result = {
        "name": name,
        "servers": len(servers),
        "active_time": total_active_time(servers),
        "energy": compute_energy(servers),
        "utilization": avg_utilization(servers),
    }

    return result

def main():
    db = Database("../data/raw/packing_trace_zone_a_v1.sqlite")
    compute_percentiles(db)
    vms = db.load_vms(limit=100)
    durations = [vm.end - vm.start for vm in vms]
    print(f"Min duration: {min(durations):.4f}")
    print(f"Max duration: {max(durations):.4f}")
    print(f"Start range: {min(vm.start for vm in vms):.2f} → {max(vm.start for vm in vms):.2f}")
    print(f"End range: {min(vm.end for vm in vms):.2f} → {max(vm.end for vm in vms):.2f}")
    algorithms = [
        ("First Fit", FirstFitScheduler),
        ("Best Fit", BestFitScheduler),
        ("Random Fit", RandomFitScheduler),
        ("Lifetime Fit", LifetimeFitScheduler)
    ]

    results = []
    for name, scheduler_class in algorithms:
        result = run_algorithm(name, scheduler_class, vms)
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