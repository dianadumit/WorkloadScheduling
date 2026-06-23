import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database
from scheduler.first_fit import FirstFitScheduler
from scheduler.best_fit import BestFitScheduler
from scheduler.random_fit import RandomFitScheduler
from scheduler.lifetime_fit import LifetimeFitScheduler
from scheduler.first_fit_shutdown import FirstFitShutdownScheduler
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

ALGORITHMS = {
    "First Fit": FirstFitScheduler,
    "Best Fit": BestFitScheduler,
    "Random Fit": RandomFitScheduler,
    "First Fit + Shutdown": FirstFitShutdownScheduler,
    "Lifetime Fit": LifetimeFitScheduler,
}


def run_algorithm(name, scheduler_class, vms):
    """Identical to the function in main.py — runs an algorithm and returns its metrics."""
    scheduler = scheduler_class()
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
def load_vms_cached(limit):
    """Load the VMs once per limit value (Streamlit cache)."""
    db = Database(DB_PATH)
    return db.load_vms(limit=limit)


# --- interface ---
st.set_page_config(page_title="VM Scheduling — Comparison", layout="wide")

st.title("VM Scheduling Algorithm Comparison")
st.caption("Select the number of VMs and two algorithms to compare energy consumption and utilization.")

# sidebar with controls
with st.sidebar:
    st.header("Configuration")

    limit = st.slider(
        "Number of VMs from the database",
        min_value=100,
        max_value=50000,
        value=5000,
        step=100,
    )

    algo_a = st.selectbox("Algorithm A", list(ALGORITHMS.keys()), index=0)
    algo_b = st.selectbox("Algorithm B", list(ALGORITHMS.keys()),
                          index=len(ALGORITHMS) - 1)

    run = st.button("Compare", type="primary", use_container_width=True)

if run:
    if algo_a == algo_b:
        st.warning("You picked the same algorithm twice. Choose two different algorithms for a useful comparison.")

    with st.spinner(f"Loading {limit} VMs and running the simulations..."):
        vms = load_vms_cached(limit)

        results = [
            run_algorithm(algo_a, ALGORITHMS[algo_a], vms),
            run_algorithm(algo_b, ALGORITHMS[algo_b], vms),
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
            r["servers_created"],
            r["servers_shutdown"],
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

    st.plotly_chart(viz.summary_dashboard(results), use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(viz.energy_bar(results), use_container_width=True)
        st.plotly_chart(viz.servers_bar(results), use_container_width=True)
    with col2:
        st.plotly_chart(viz.utilization_grouped_bar(results), use_container_width=True)
        st.plotly_chart(viz.active_time_bar(results), use_container_width=True)

else:
    st.info("Configure the parameters in the sidebar and press **Compare**.")