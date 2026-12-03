"""Plotly chart builders for the Counterparty Credit Risk Monitor."""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go

from src.ccr_engine import SERIES_COLORS


def build_intraday_trend_figure(trend_rows: list[dict[str, Any]]) -> go.Figure:
    """Build the Intraday exposure & limits Plotly line chart."""
    fig = go.Figure()

    if not trend_rows:
        fig.update_layout(
            height=290,
            margin=dict(l=16, r=16, t=36, b=28),
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            annotations=[
                dict(
                    text="No snapshots in current filter selection",
                    xref="paper",
                    yref="paper",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                    font=dict(size=13, color="#767676"),
                )
            ],
        )
        return fig

    times = [row["time"] for row in trend_rows]
    mode = "lines+markers" if len(times) == 1 else "lines"

    series_specs = [
        ("EE", "EE", SERIES_COLORS["EE"], 2.4),
        ("PFE", "PFE", SERIES_COLORS["PFE"], 2.6),
        ("Limit", "Limit", SERIES_COLORS["Limit"], 2.2),
    ]

    for field, label, color, width in series_specs:
        fig.add_trace(
            go.Scatter(
                x=times,
                y=[row[field] for row in trend_rows],
                name=label,
                mode=mode,
                line=dict(color=color, width=width),
                marker=dict(size=7, color=color),
                hovertemplate=f"{label}: $%{{y:.1f}}m<extra></extra>",
            )
        )

    fig.update_layout(
        height=290,
        margin=dict(l=12, r=12, t=36, b=24),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=12, color="#1a1c1f"),
        ),
        xaxis=dict(
            title=None,
            showgrid=False,
            linecolor="#ededed",
            tickfont=dict(size=11, color="#767676"),
            type="category",
        ),
        yaxis=dict(
            title=None,
            rangemode="tozero",
            tickprefix="$",
            ticksuffix="m",
            gridcolor="#f0f0f0",
            zerolinecolor="#e5e5e5",
            tickfont=dict(size=11, color="#767676"),
        ),
    )
    return fig
