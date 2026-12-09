# Energy-Efficient VM Scheduling in Cloud Data Centers

A discrete-event simulator that replays real Azure VM requests on a simulated IaaS cloud and compares VM placement strategies by **energy consumption** and **server utilization**.

The project grew out of my bachelor's thesis at the Technical University of Cluj-Napoca. It shows that two ideas save a lot of energy compared with a plain First Fit baseline: grouping VMs that finish around the same time on the same servers, and turning off servers that stay idle.

---

## Highlights

- **7 placement strategies**, from classic bin-packing heuristics to lifetime-aware and batch placement.
- **Real workload:** VM requests from the public [Azure Packing Trace 2020](https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md), read from SQLite.
- **Two-dimensional placement:** a VM fits on a server only if both CPU and memory are free for the whole time the VMs overlap.
- **Server power states** (active, idle, off) with a linear power model and a start-up cost.
- **Interactive comparison app** built with Streamlit and Plotly, plus publication-quality plots with Matplotlib.

## Results

A 6-hour window of the trace (`WINDOW_DAYS = 6/24`, 613 servers under First Fit), from [`src/plots/metrics.csv`](src/plots/metrics.csv). Other windows give different absolute values.

| Strategy | Energy (kWh) | vs. First Fit | Temporal utilization | Resource utilization |
|---|---:|---:|---:|---:|
| First Fit (baseline) | 69,863 | – | 18.1% | 40.1% |
| Best Fit | 69,862 | 0.0% | 20.5% | 39.0% |
| Random Fit | 70,184 | +0.5% | 25.4% | 28.9% |
| First Fit + Shutdown | 16,037 | −77.0% | 93.4% | 40.1% |
| Batch BFD | 14,469 | −79.3% | 93.0% | 41.7% |
| LifetimeClassFit | 11,486 | −83.6% | 64.8% | 53.4% |
| **Lifetime Fit** | **10,165** | **−85.4%** | 82.3% | 49.2% |

- **Temporal utilization** is the share of a server's powered-on time during which it runs at least one VM.
- **Resource utilization** is the average share of a server's cores in use while it is active.

<p align="center">
  <img src="src/plots/final_energy_bar.png" alt="Total energy per strategy" width="70%">
</p>

| Cumulative energy over time | Powered-on servers over time |
|---|---|
| ![Cumulative energy](src/plots/cumulative_energy_over_time.png) | ![Servers on](src/plots/servers_on_over_time.png) |

---

## How it works

### Simulation

1. **Load VMs.** `data/database.py` reads the VMs that start inside the chosen window (`WINDOW_DAYS`), with their start time, end time, cores and memory.
2. **Build events.** `simulation/simulator.py` turns every VM into a *start* and an *end* event, sorted by time. If two events happen at the same moment, the *end* comes first.
3. **Replay.** On *start*, the scheduler places the VM. On *end*, the VM leaves its server, and strategies with shutdown may turn idle servers off.
4. **Measure.** Each server records a timeline of its states (`active`, `idle`, `off`), from which `evaluation/` computes energy and utilization.

### Energy model (`evaluation/energy.py`)

| State | Power |
|---|---|
| Active | `P_idle + u · (P_max − P_idle)`, where `u` is the server's core utilization |
| Idle (on, no VMs) | `P_idle` = 50 W |
| Off | 0 W |
| Each switch to active | + 0.1 kWh start-up cost |

`P_max` is 200 W. Trace times are in days and are converted to hours for energy.

### Server shutdown policy

Strategies built on `IdleShutdownBaseScheduler` turn off an idle server when both conditions hold:

- it has been idle longer than `IDLE_THRESHOLD` (0.014 days, about 20 minutes);
- the average load of the active servers is below `LOAD_THRESHOLD` (50%).

At least one server always stays on. Servers that are off are switched back on before any new server is created.

### Placement strategies (`scheduler/`)

| Strategy | Idea |
|---|---|
| **First Fit** | First server with enough room |
| **Best Fit** | Server left with the fewest free cores after placement |
| **Random Fit** | First server with room, in a random (seeded) order |
| **First Fit + Shutdown** | First Fit, plus turning idle servers off |
| **Lifetime Fit** | Server whose VMs end closest to the new VM's end time, so servers empty out together and can be turned off |
| **LifetimeClassFit** | Classifies VMs as short, medium or long (by the P50 and P90 of durations) and keeps each class on its own servers |
| **Batch BFD** | Collects VMs for a short window (`BATCH_WINDOW`) and places them largest first, using Best Fit Decreasing |

---

## Getting started

### 1. Install

Python 3.12 is recommended.

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\activate
```
```powershell
pip install -r requirements.txt
```

### 2. Get the dataset

The trace is about 180 MB, so it is not stored in this repository.

1. Download the **Azure Packing Trace 2020** archive from the [Azure Public Dataset](https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md) page.
2. Extract it and put the SQLite file here:
   ```
   data/raw/packing_trace_zone_a_v1.sqlite
   ```

### 3. Run

All commands run from the project root.

| Command | What it does |
|---|---|
| `python src/main.py` | Runs all 7 strategies and prints the metrics |
| `streamlit run src/app.py` | Opens the interactive app to compare two strategies on a chosen window (1–24 h) |
| `python src/generate_plots.py` | Runs all strategies and saves the plots and `metrics.csv` to `src/plots/` |

### Configuration (`config.py`)

| Setting | Meaning | Default |
|---|---|---|
| `WINDOW_DAYS` | How much of the trace to replay, in days | `1/24` (1 hour) |
| `SERVER_CORES`, `SERVER_MEMORY` | Capacity of each simulated server | `4`, `16` |
| `IDLE_THRESHOLD` | Idle time before a server may be turned off, in days | `0.014` |
| `LOAD_THRESHOLD` | Turn servers off only below this average load | `0.5` |
| `BATCH_WINDOW` | Batch length for Batch BFD, in days | `0.02` |

---

## Project structure

```
WorkloadScheduling/
├── config.py              simulation settings
├── core/                  VM, Server (with state timeline), duration classifier
├── data/                  SQLite loader and duration percentiles
├── scheduler/             the 7 placement strategies
├── simulation/            event-driven simulator
├── evaluation/            energy model and utilization metrics
└── src/
    ├── main.py            command-line comparison
    ├── app.py             Streamlit app
    ├── visualization.py   Plotly charts for the app
    ├── generate_plots.py  Matplotlib plots and metrics.csv
    └── plots/             generated results
```

## Tech stack

Python 3.12 · SQLite · NumPy · Matplotlib · Plotly · Streamlit

## Dataset and citation

The workload comes from the **Azure Packing Trace 2020**, released by Microsoft under the CC-BY 4.0 license as part of the [Azure Public Dataset](https://github.com/Azure/AzurePublicDataset). It accompanies the paper:

> Ori Hadary et al. *Protean: VM Allocation Service at Scale.* OSDI 2020.
