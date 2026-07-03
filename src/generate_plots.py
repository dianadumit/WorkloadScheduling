import os
import sys
import io
import contextlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib as mpl
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database
from scheduler.first_fit import FirstFitScheduler
from scheduler.best_fit import BestFitScheduler
from scheduler.random_fit import RandomFitScheduler
from scheduler.lifetime_fit import LifetimeFitScheduler
from scheduler.first_fit_shutdown import FirstFitShutdownScheduler
from scheduler.batch_bfd import BatchBestFitDecreasingScheduler
from scheduler.lifetime_class_fit import LifetimeClassFitScheduler
from core.classifier import DurationClassifier
from simulation.simulator import Simulator

# ACEEASI functie de energie ca aplicatia (nu se rescrie nimic)
from evaluation.energy import compute_energy
from evaluation.metrics import (total_active_time, avg_temporal_utilization,
                                avg_resource_utilization, count_servers_by_state)

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
WINDOW_DAYS = 1.0    # VM-urile care pornesc in primele 24h
N_POINTS = 120        # puncte pe axa de timp
BATCH_WINDOW = 0.01
OUTDIR = "plots"

mpl.rcParams.update({
    "font.family": "serif", "font.size": 10,
    "axes.linewidth": 0.8, "axes.edgecolor": "#333333",
    "axes.grid": True, "grid.color": "#dddddd", "grid.linewidth": 0.6,
    "figure.dpi": 150,
})
COLORS = {
    "First Fit": "#4477AA", "Best Fit": "#66CCEE", "Random Fit": "#AAAAAA",
    "First Fit + Shutdown": "#228833", "Lifetime Fit": "#CCBB44",
    "LifetimeClassFit": "#EE6677", "Batch BFD": "#AA3377",
}
def cf(name): return COLORS.get(name, "#000000")


# ----------------------------------------------------------------------
# Aliniere garantata: energia la t = compute_energy pe timeline TAIAT la t
# ----------------------------------------------------------------------
class _ClippedServer:
    """Server cu timeline taiat la t. Expune tot ce citeste compute_energy."""
    __slots__ = ("timeline", "all_vms", "total_cores", "total_memory")
    def __init__(self, server, t):
        tl = []
        for iv in server.timeline:
            if iv["start"] >= t:
                continue
            end = iv["end"] if iv["end"] <= t else t
            if end > iv["start"]:
                tl.append({"state": iv["state"], "start": iv["start"], "end": end})
        self.timeline = tl
        self.all_vms = server.all_vms
        self.total_cores = server.total_cores
        self.total_memory = server.total_memory


def energy_at(servers, t):
    """Energia consumata pana la t, folosind EXACT compute_energy pe timeline taiat."""
    clipped = [_ClippedServer(s, t) for s in servers]
    with contextlib.redirect_stdout(io.StringIO()):   # ascund [ENERGY] debug
        return compute_energy(clipped)


def servers_on_at(servers, t):
    c = 0
    for s in servers:
        for iv in s.timeline:
            if iv["state"] in ("active", "idle") and iv["start"] <= t < iv["end"]:
                c += 1
                break
    return c


def horizon_of(servers):
    """Ultimul moment din timeline (unde se termina totul)."""
    m = 0.0
    for s in servers:
        for iv in s.timeline:
            if iv["end"] > m:
                m = iv["end"]
    return m


# ----------------------------------------------------------------------
# grafice
# ----------------------------------------------------------------------
def fig_cumulative(results, max_t):
    t_grid = np.linspace(0, max_t, N_POINTS)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for name, servers in results.items():
        y = [energy_at(servers, t) for t in t_grid]
        ax.plot(t_grid, y, label=name, color=cf(name), linewidth=1.8)
    ax.set_xlabel("Time (days)"); ax.set_ylabel("Energy consumed (kWh)")
    ax.set_title("Cumulative energy consumption", fontsize=11, fontweight="bold")
    ax.set_xlim(0, max_t)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout(); save(fig, "cumulative_energy_over_time")


def fig_servers_on(results, max_t):
    t_grid = np.linspace(0, max_t, N_POINTS)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for name, servers in results.items():
        y = [servers_on_at(servers, t) for t in t_grid]
        ax.plot(t_grid, y, label=name, color=cf(name), linewidth=1.8)
    ax.set_xlabel("Time (days)"); ax.set_ylabel("Powered-on servers")
    ax.set_title("Powered-on servers over time", fontsize=11, fontweight="bold")
    ax.set_xlim(0, max_t)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); save(fig, "servers_on_over_time")


def fig_final_bar(metrics_rows):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    names = [r[0] for r in metrics_rows]
    energies = [r[4] for r in metrics_rows]
    bars = ax.bar(names, energies, color=[cf(n) for n in names],
                  alpha=0.85, edgecolor="black", linewidth=0.5)
    for b, e in zip(bars, energies):
        ax.text(b.get_x() + b.get_width()/2, e + max(energies)*0.01,
                f"{e:.0f}", ha="center", fontsize=8)
    ax.set_ylabel("Total energy (kWh)")
    ax.set_title("Total energy per heuristic", fontsize=11, fontweight="bold")
    ax.set_ylim(0, max(energies) * 1.12)
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right", fontsize=8)
    fig.tight_layout(); save(fig, "final_energy_bar")


def save(fig, name):
    fig.savefig(os.path.join(OUTDIR, name + ".png"), bbox_inches="tight")
    fig.savefig(os.path.join(OUTDIR, name + ".pdf"), bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {name}.png / .pdf")


# ----------------------------------------------------------------------
# main
# ----------------------------------------------------------------------
def main():
    os.makedirs(OUTDIR, exist_ok=True)
    db = Database("../data/raw/packing_trace_zone_a_v1.sqlite")

    cur = db.connection.cursor()
    cur.execute("""SELECT endtime - starttime AS d FROM vm
                   WHERE endtime IS NOT NULL ORDER BY RANDOM() LIMIT 100000""")
    durs = np.array([r["d"] for r in cur.fetchall() if r["d"] is not None])
    p50, p90 = np.percentile(durs, 50), np.percentile(durs, 90)
    classifier = DurationClassifier(p50, p90)
    print(f"P50={p50:.4f} P90={p90:.4f}")

    vms = db.load_vms(window_days=WINDOW_DAYS)
    print(f"  {len(vms)} VMs loaded")

    algorithms = [
        ("First Fit", lambda: FirstFitScheduler()),
        ("Best Fit", lambda: BestFitScheduler()),
        ("Random Fit", lambda: RandomFitScheduler()),
        ("First Fit + Shutdown", lambda: FirstFitShutdownScheduler()),
        ("Lifetime Fit", lambda: LifetimeFitScheduler()),
        ("LifetimeClassFit", lambda: LifetimeClassFitScheduler(classifier)),
        ("Batch BFD", lambda: BatchBestFitDecreasingScheduler(window=BATCH_WINDOW)),
    ]

    results = {}
    metrics_rows = []
    for name, make in algorithms:
        print(f"Running {name}...")
        with contextlib.redirect_stdout(io.StringIO()):
            servers = Simulator(make()).run(list(vms))
        results[name] = servers
        total, shutdown = count_servers_by_state(servers)
        with contextlib.redirect_stdout(io.StringIO()):
            e = compute_energy(servers)
        active = total_active_time(servers)
        tutil = avg_temporal_utilization(servers)
        rutil = avg_resource_utilization(servers)
        metrics_rows.append((name, total, shutdown, active, e, tutil, rutil))

    print("\n" + "=" * 92)
    print(f"{'Algorithm':<22}{'Created':>8}{'Shutdown':>9}{'Active':>11}{'Energy':>11}{'TempU':>8}{'ResU':>8}")
    print("-" * 92)
    for r in metrics_rows:
        print(f"{r[0]:<22}{r[1]:>8}{r[2]:>9}{r[3]:>11.2f}{r[4]:>11.2f}{r[5]:>8.4f}{r[6]:>8.4f}")
    print("=" * 92)

    # verificare de aliniere: ultimul punct al curbei == energia din tabel
    print("\nAlignment check (curve endpoint vs table):")
    for name, servers in results.items():
        mt = horizon_of(servers)
        e_curve = energy_at(servers, mt)
        e_table = next(r[4] for r in metrics_rows if r[0] == name)
        ok = "OK" if abs(e_curve - e_table) < 1.0 else "MISMATCH"
        print(f"  {name:<22} table={e_table:>10.1f}  curve_end={e_curve:>10.1f}  [{ok}]")

    with open(os.path.join(OUTDIR, "metrics.csv"), "w") as f:
        f.write("algorithm,servers_created,servers_shutdown,active_time,energy,temporal_util,resource_util\n")
        for r in metrics_rows:
            f.write(f"{r[0]},{r[1]},{r[2]},{r[3]:.4f},{r[4]:.4f},{r[5]:.6f},{r[6]:.6f}\n")
    print(f"\nMetrics saved to {OUTDIR}/metrics.csv")

    # axa comuna: pana la cel mai tarziu final dintre toti algoritmii
    max_t = max(horizon_of(s) for s in results.values())
    print(f"Full horizon: {max_t:.2f} days")
    print("Generating plots...")
    fig_cumulative(results, max_t)
    fig_servers_on(results, max_t)
    fig_final_bar(metrics_rows)
    print(f"\nDone. Files in ./{OUTDIR}/")


if __name__ == "__main__":
    main()