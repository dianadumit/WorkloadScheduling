import plotly.graph_objects as go
from plotly.subplots import make_subplots
from core.classifier import DurationClassifier
from scheduler.lifetime_class_fit import LifetimeClassFitScheduler


# consistent palette across all charts
_COLORS = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3", "#937860"]

def _color_map(results):
    """Assign a stable color to each algorithm by name."""
    return {r["name"]: _COLORS[i % len(_COLORS)] for i, r in enumerate(results)}


def energy_bar(results):
    """Bar chart: total energy consumed (kWh) per algorithm. Lower is better."""
    colors = _color_map(results)
    names = [r["name"] for r in results]
    energies = [r["energy"] for r in results]

    fig = go.Figure(
        data=[go.Bar(
            x=names,
            y=energies,
            marker_color=[colors[n] for n in names],
            text=[f"{e:,.0f}" for e in energies],
            textposition="outside",
        )]
    )
    fig.update_layout(
        title="Total energy consumed (kWh) — lower is better",
        yaxis_title="Energy (kWh)",
        xaxis_title="Algorithm",
        template="plotly_white",
        showlegend=False,
    )
    return fig


def utilization_grouped_bar(results):
    """Grouped bars: temporal vs resource utilization per algorithm. Higher is better."""
    names = [r["name"] for r in results]
    temporal = [r["temporal_util"] for r in results]
    resource = [r["resource_util"] for r in results]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Temporal Utilization",
        x=names, y=temporal,
        marker_color="#4C72B0",
        text=[f"{v:.2f}" for v in temporal],
        textposition="outside",
    ))
    fig.add_trace(go.Bar(
        name="Resource Utilization",
        x=names, y=resource,
        marker_color="#55A868",
        text=[f"{v:.2f}" for v in resource],
        textposition="outside",
    ))
    fig.update_layout(
        title="Utilization — higher is better",
        yaxis_title="Utilization (0-1)",
        xaxis_title="Algorithm",
        barmode="group",
        template="plotly_white",
        yaxis_range=[0, 1.1],
    )
    return fig


def servers_bar(results):
    """Grouped bars: servers created vs servers shut down per algorithm."""
    names = [r["name"] for r in results]
    created = [r["servers_created"] for r in results]
    shutdown = [r["servers_shutdown"] for r in results]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Servers created",
        x=names, y=created,
        marker_color="#8172B3",
        text=created, textposition="outside",
    ))
    fig.add_trace(go.Bar(
        name="Servers shut down",
        x=names, y=shutdown,
        marker_color="#C44E52",
        text=shutdown, textposition="outside",
    ))
    fig.update_layout(
        title="Servers created vs shut down early",
        yaxis_title="Number of servers",
        xaxis_title="Algorithm",
        barmode="group",
        template="plotly_white",
    )
    return fig


def active_time_bar(results):
    """Bars: total active time (fractional days) per algorithm. Lower = servers emptied faster."""
    colors = _color_map(results)
    names = [r["name"] for r in results]
    active = [r["active_time"] for r in results]

    fig = go.Figure(
        data=[go.Bar(
            x=names, y=active,
            marker_color=[colors[n] for n in names],
            text=[f"{a:.1f}" for a in active],
            textposition="outside",
        )]
    )
    fig.update_layout(
        title="Total active time (days) — lower = better consolidation",
        yaxis_title="Active time (days)",
        xaxis_title="Algorithm",
        template="plotly_white",
        showlegend=False,
    )
    return fig


def summary_dashboard(results):
    """
    A single dashboard with all four metrics in a 2x2 subplot grid.
    Useful for a quick overall view.
    """
    names = [r["name"] for r in results]

    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            "Energy (kWh) — lower is better",
            "Active time (days) — lower is better",
            "Temporal utilization — higher is better",
            "Resource utilization — higher is better",
        ),
    )

    fig.add_trace(go.Bar(x=names, y=[r["energy"] for r in results],
                         marker_color="#C44E52", showlegend=False), row=1, col=1)
    fig.add_trace(go.Bar(x=names, y=[r["active_time"] for r in results],
                         marker_color="#DD8452", showlegend=False), row=1, col=2)
    fig.add_trace(go.Bar(x=names, y=[r["temporal_util"] for r in results],
                         marker_color="#4C72B0", showlegend=False), row=2, col=1)
    fig.add_trace(go.Bar(x=names, y=[r["resource_util"] for r in results],
                         marker_color="#55A868", showlegend=False), row=2, col=2)

    fig.update_layout(
        title_text="Comparative dashboard — metrics summary",
        template="plotly_white",
        height=700,
    )
    return fig