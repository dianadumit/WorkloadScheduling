from data.database import Database
from scheduler.first_fit import FirstFitScheduler
from scheduler.best_fit import BestFitScheduler
from scheduler.random_fit import RandomFitScheduler
from scheduler.lifetime_fit import LifetimeFitScheduler
from scheduler.first_fit_shutdown import FirstFitShutdownScheduler
from scheduler.batch_bfd import BatchBestFitDecreasingScheduler
from core.classifier import DurationClassifier
from scheduler.lifetime_class_fit import LifetimeClassFitScheduler
from evaluation.metrics import (
    total_active_time,
    avg_temporal_utilization,
    avg_resource_utilization,
    count_servers_by_state,
)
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

    return p50, p90


def run_algorithm(name, scheduler, vms):
    """Runs one already-built scheduler instance and returns its metrics."""
    sim = Simulator(scheduler)
    servers = sim.run(vms)

    total, shutdown = count_servers_by_state(servers)

    return {
        "name": name,
        "servers_created": total,
        "servers_shutdown": shutdown,
        "active_time": total_active_time(servers),
        "energy": compute_energy(servers),
        "temporal_util": avg_temporal_utilization(servers),
        "resource_util": avg_resource_utilization(servers),
    }


def main():
    db = Database("../data/raw/packing_trace_zone_a_v1.sqlite")
    p50, p90 = compute_percentiles(db)
    classifier = DurationClassifier(p50, p90)

    vms = db.load_vms(window_days=0.07)

    starts = [vm.start for vm in vms]
    ends = [vm.end for vm in vms]
    print(f"\n[INPUT] start range: {min(starts):.3f} .. {max(starts):.3f}")
    print(f"[INPUT] end range:   {min(ends):.3f} .. {max(ends):.3f}")
    print(f"[INPUT] start P50={np.percentile(starts, 50):.3f} "
          f"P90={np.percentile(starts, 90):.3f} "
          f"P99={np.percentile(starts, 99):.3f}")

    # listă de (nume, instanță proaspătă) — fiecare scheduler e construit aici
    algorithms = [
        ("First Fit", FirstFitScheduler()),
        ("Best Fit", BestFitScheduler()),
        ("Random Fit", RandomFitScheduler()),
        ("First Fit + Shutdown", FirstFitShutdownScheduler()),
        ("Lifetime Fit", LifetimeFitScheduler()),
        ("LifetimeClassFit", LifetimeClassFitScheduler(classifier)),
        ("Batch BFD", BatchBestFitDecreasingScheduler(window=0.01)),
    ]

    results = []
    for name, scheduler in algorithms:
        result = run_algorithm(name, scheduler, vms)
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