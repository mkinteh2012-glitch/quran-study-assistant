"""Plotly chart builders for the learning dashboard."""
from __future__ import annotations

import datetime as dt
from collections import Counter

import pandas as pd
import plotly.graph_objects as go

MEMORIZED = "#2a78d6"  # categorical slot 1
LEARNING = "#eb6834"   # categorical slot 2
CONFIG = {"displayModeBar": False}
FONT = dict(family="Inter, system-ui, sans-serif", size=13)


def _layout(fig: go.Figure, title: str, height: int = 320) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=15)), height=height, font=FONT,
        margin=dict(l=10, r=10, t=60, b=10), paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", hovermode="x unified", bargap=0.25,
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="right", x=1,
                    traceorder="normal"),
    )
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.18)", zeroline=False)
    fig.update_xaxes(showgrid=False)
    return fig


def juz_progress(memo: dict[int, dict], ayah_juz: dict[int, int]) -> go.Figure:
    totals = Counter(ayah_juz.values())
    mem = Counter(ayah_juz[a] for a, r in memo.items() if r["status"] == "memorized")
    lrn = Counter(ayah_juz[a] for a, r in memo.items() if r["status"] == "learning")
    juz = list(range(1, 31))
    pct = lambda c, j: round(100 * c[j] / totals[j], 1)
    fig = go.Figure()
    fig.add_bar(x=juz, y=[pct(mem, j) for j in juz], name="Memorized", marker_color=MEMORIZED,
                customdata=[mem[j] for j in juz],
                hovertemplate="%{y}%% (%{customdata} ayahs)<extra>Memorized</extra>")
    fig.add_bar(x=juz, y=[pct(lrn, j) for j in juz], name="Learning", marker_color=LEARNING,
                customdata=[lrn[j] for j in juz],
                hovertemplate="%{y}%% (%{customdata} ayahs)<extra>Learning</extra>")
    fig.update_layout(barmode="stack")
    fig.update_traces(marker_line_width=0)
    fig.update_xaxes(title="Juz", tickangle=0, nticks=16)
    fig.update_yaxes(title="% of juz", range=[0, 100], ticksuffix="%")
    return _layout(fig, "Progress by juz")


def activity_chart(activity: list[dict], days: int = 30) -> go.Figure:
    end = dt.date.today()
    dates = [(end - dt.timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
    counts = Counter(r["day"] for r in activity)
    fig = go.Figure(go.Bar(x=pd.to_datetime(dates), y=[counts[d] for d in dates],
                           marker_color=MEMORIZED, marker_line_width=0,
                           hovertemplate="%{x|%b %d}: %{y} actions<extra></extra>"))
    fig.update_yaxes(title="Study actions", rangemode="tozero")
    return _layout(fig, f"Study activity · last {days} days")


def quiz_chart(results: list[dict]) -> go.Figure:
    df = pd.DataFrame(results)
    df["score"] = (100 * df["correct"] / df["total"]).round(0)
    df["n"] = range(1, len(df) + 1)
    fig = go.Figure(go.Scatter(
        x=df["n"], y=df["score"], mode="lines+markers", line=dict(width=2, color=MEMORIZED),
        marker=dict(size=9, color=MEMORIZED, line=dict(width=2, color="white")),
        customdata=df[["quiz_type", "correct", "total", "taken"]],
        hovertemplate="Quiz %{x}: %{y}%% (%{customdata[1]}/%{customdata[2]})<br>%{customdata[3]}<extra></extra>",
    ))
    fig.update_xaxes(title="Quiz #", tickformat="d", nticks=10)
    fig.update_yaxes(title="Score", range=[0, 105], ticksuffix="%")
    return _layout(fig, "Quiz scores")
