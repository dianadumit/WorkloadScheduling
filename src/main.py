from data.database import Database
from scheduler.first_fit import FirstFitScheduler
from scheduler.best_fit import BestFitScheduler
from scheduler.random_fit import RandomFitScheduler
from scheduler.lifetime_fit import LifetimeFitScheduler
from scheduler.first_fit_shutdown import FirstFitShutdownScheduler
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
    if name in ("Lifetime Fit", "LifetimeClassFit"):
        print(f"\n  ===== {name} — verificare manuala server cu cel mai mult active =====")

        # gaseste serverul cu cel mai mult timp activ
        def srv_active(s):
            return sum(i["end"] - i["start"] for i in s.timeline if i["state"] == "active")

        worst = max(servers, key=srv_active)
        print(f"  Server {worst.server_id}: {len(worst.all_vms)} VMs")
        print(f"  Timeline complet:")
        for i in worst.timeline:
            dur_days = i["end"] - i["start"]
            print(f"    {i['state']:7s} de la {i['start']:.3f} la {i['end']:.3f}  (durata {dur_days:.3f} zile)")
        # cat timp e ACTIV in total pe acest server
        act = srv_active(worst)
        print(f"  => total ACTIV pe acest server: {act:.3f} zile")
        # cate VM-uri ruleaza simultan la varf
        import numpy as np
        # esantionam cateva momente
        ends = [vm.end for vm in worst.all_vms]
        starts = [vm.start for vm in worst.all_vms]
        print(f"  VM start range: {min(starts):.3f} .. {max(starts):.3f}")
        print(f"  VM end range:   {min(ends):.3f} .. {max(ends):.3f}")
    # DEBUG temporar: câte VM-uri au fost plasate efectiv
    total_placed = sum(len(s.all_vms) for s in servers)
    print(f"[DEBUG] {name}: VM-uri plasate = {total_placed} (din {len(vms)})")
    # DEBUG detaliat per server
    active_per_server = []
    vms_per_server = []
    for s in servers:
        act = sum(i["end"] - i["start"] for i in s.timeline if i["state"] == "active")
        active_per_server.append(act)
        vms_per_server.append(len(s.all_vms))

    import numpy as np
    print(f"    [SRV] {name}: "
          f"servers={len(servers)} "
          f"vms/srv avg={np.mean(vms_per_server):.0f} max={max(vms_per_server)} "
          f"active/srv avg={np.mean(active_per_server):.3f} max={max(active_per_server):.3f}")

    # DEBUG: dump primele 3 servere — VM-uri și timeline
    if name in ("Lifetime Fit", "LifetimeClassFit"):
        print(f"\n  ===== {name} — anatomie servere =====")
        for s in servers[:3]:
            durations = [round(vm.end - vm.start, 3) for vm in s.all_vms]
            ends = [round(vm.end, 2) for vm in s.all_vms]
            active = sum(i["end"] - i["start"] for i in s.timeline if i["state"] == "active")
            print(f"  Server {s.server_id}: {len(s.all_vms)} VMs, active={active:.3f}")
            print(f"    durations (primele 10): {sorted(durations)[:10]}")
            print(f"    end times min={min(ends):.2f} max={max(ends):.2f} spread={max(ends) - min(ends):.2f}")
            print(f"    timeline: {[(i['state'], round(i['start'], 2), round(i['end'], 2)) for i in s.timeline[:6]]}")

        # DEBUG: spread de end time per server (cât de "amestecate" sunt plecările)
    import numpy as np
    spreads = []
    for s in servers:
        if len(s.all_vms) >= 2:
            ends = [vm.end for vm in s.all_vms]
            spreads.append(max(ends) - min(ends))
    if spreads:
        spreads = np.array(spreads)
        print(f"    [SPREAD] {name}: "
            f"end-time spread per server -> "
            f"median={np.median(spreads):.3f}  "
            f"mean={np.mean(spreads):.3f}  "
            f"max={np.max(spreads):.3f}")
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

    vms = db.load_vms(window_days=0.25)

    starts = [vm.start for vm in vms]
    ends = [vm.end for vm in vms]
    import numpy as np
    print(f"\n[INPUT] start range: {min(starts):.3f} .. {max(starts):.3f}")
    print(f"[INPUT] end range:   {min(ends):.3f} .. {max(ends):.3f}")
    print(
        f"[INPUT] start P50={np.percentile(starts, 50):.3f} P90={np.percentile(starts, 90):.3f} P99={np.percentile(starts, 99):.3f}")
    # listă de (nume, instanță proaspătă) — fiecare scheduler e construit aici
    algorithms = [
        ("First Fit", FirstFitScheduler()),
        ("Best Fit", BestFitScheduler()),
        ("Random Fit", RandomFitScheduler()),
        ("First Fit + Shutdown", FirstFitShutdownScheduler()),
        ("Lifetime Fit", LifetimeFitScheduler()),
        ("LifetimeClassFit", LifetimeClassFitScheduler(classifier)),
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