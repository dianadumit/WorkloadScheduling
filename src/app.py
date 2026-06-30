import streamlit as st
import sys
import os
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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

import visualization as viz


# --- configuration ---
DB_PATH = "../data/raw/packing_trace_zone_a_v1.sqlite"


@st.cache_data(show_spinner=False)
def get_thresholds():
    """Estimate the P50 / P90 duration thresholds from a broad sample of the trace."""
    db = Database(DB_PATH)
    cursor = db.connection.cursor()
    cursor.execute("""
        SELECT endtime - starttime AS duration
        FROM vm
        WHERE endtime IS NOT NULL
        ORDER BY RANDOM()
        LIMIT 100000
    """)
    rows = cursor.fetchall()
    durations = np.array([r["duration"] for r in rows if r["duration"] is not None])
    return float(np.percentile(durations, 50)), float(np.percentile(durations, 90))


def build_algorithms(classifier):
    """
    Returns a dict name -> factory function.
    Each factory builds a FRESH scheduler instance (each run starts clean).
    LifetimeClassFit needs the classifier; the others do not.
    """
    return {
        "First Fit": lambda: FirstFitScheduler(),
        "Best Fit": lambda: BestFitScheduler(),
        "Random Fit": lambda: RandomFitScheduler(),
        "First Fit + Shutdown": lambda: FirstFitShutdownScheduler(),
        "Lifetime Fit": lambda: LifetimeFitScheduler(),
        "LifetimeClassFit": lambda: LifetimeClassFitScheduler(classifier),
        "Batch BFD": lambda: BatchBestFitDecreasingScheduler(window=0.05)
    }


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


@st.cache_data(show_spinner=False)
def load_vms_cached(window_days):
    db = Database(DB_PATH)
    return db.load_vms(window_days=window_days)


# --- build classifier + algorithm factories once ---
p50, p90 = get_thresholds()
classifier = DurationClassifier(p50, p90)
ALGO_BUILDERS = build_algorithms(classifier)
algo_names = list(ALGO_BUILDERS.keys())


# --- interface ---
st.set_page_config(page_title="VM Scheduling — Comparison", layout="wide")

st.title("VM Scheduling Algorithm Comparison")
st.caption("Select a time window and two algorithms to compare energy consumption and utilization.")

# sidebar with controls
with st.sidebar:
    st.header("Configuration")

    window_hours = st.slider(
        "Time window (hours of trace)",
        min_value=1, max_value=24, value=6, step=1,
    )
    window_days = window_hours / 24.0

    algo_a = st.selectbox("Algorithm A", algo_names, index=0)
    algo_b = st.selectbox("Algorithm B", algo_names, index=len(algo_names) - 1)

    run = st.button("Compare", type="primary",  width='stretch')

if run:
    if algo_a == algo_b:
        st.warning("You picked the same algorithm twice. Choose two different algorithms for a useful comparison.")

    with st.spinner(f"Loading VMs from first {window_hours}h and running the simulations..."):
        vms = load_vms_cached(window_days)
        results = [
            run_algorithm(algo_a, ALGO_BUILDERS[algo_a](), vms),
            run_algorithm(algo_b, ALGO_BUILDERS[algo_b](), vms),
        ]

    st.success(f"Simulation complete on {len(vms)} VMs.")

    # --- metrics table ---
    st.subheader("Metrics")
    table = {
        "Metric": [
            "Servers created",
            "Servers shut down",
            "Active time (days)",
            "Energy (kWh)",
            "Temporal utilization",
            "Resource utilization",
        ],
    }
    for r in results:
        table[r["name"]] = [
            str(r["servers_created"]),
            str(r["servers_shutdown"]),
            f"{r['active_time']:.2f}",
            f"{r['energy']:.2f}",
            f"{r['temporal_util']:.4f}",
            f"{r['resource_util']:.4f}",
        ]
    st.table(table)

    # --- direct energy comparison ---
    e_a, e_b = results[0]["energy"], results[1]["energy"]
    if min(e_a, e_b) > 0:
        better = results[0] if e_a < e_b else results[1]
        worse = results[1] if e_a < e_b else results[0]
        saving = (1 - better["energy"] / worse["energy"]) * 100
        st.info(
            f"**{better['name']}** consumes **{saving:.1f}%** less energy "
            f"than **{worse['name']}** on this workload."
        )

    # --- charts ---
    st.subheader("Charts")
    st.plotly_chart(viz.summary_dashboard(results),  width='stretch')

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(viz.energy_bar(results),   width='stretch')
        st.plotly_chart(viz.servers_bar(results),  width='stretch')
    with col2:
        st.plotly_chart(viz.utilization_grouped_bar(results),  width='stretch')
        st.plotly_chart(viz.active_time_bar(results),  width='stretch')

else:
    st.info("Configure the parameters in the sidebar and press **Compare**.")