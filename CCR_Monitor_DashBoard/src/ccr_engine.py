"""Core data loading and risk calculation engine for the Counterparty Credit Risk Monitor."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

DEFAULT_SNAPSHOT_PATH = Path(__file__).resolve().parent.parent / "data" / "ccr_snapshot.json"
FILTER_KEYS = ("region", "sector", "product", "counterparty")
SERIES_COLORS = {"EE": "#237e95", "PFE": "#345b9d", "Limit": "#a2aebc"}


def load_snapshot(path: Path | str | None = None) -> dict[str, Any]:
    """Load the CCR snapshot JSON dataset."""
    target = Path(path) if path is not None else DEFAULT_SNAPSHOT_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def format_money(value: float) -> str:
    return f"${value:.1f}m"


def format_pct(value: float) -> str:
    return f"{value:.1f}%"


def format_signed_money(value: float) -> str:
    return f"{'+' if value >= 0 else '−'}{format_money(abs(value))}"


def calc_utilization(pfe: float, limit: float) -> float:
    return (100.0 * pfe / limit) if limit else 0.0


def get_tone(utilization: float) -> str:
    return "breach" if utilization >= 100.0 else ("watch" if utilization >= 80.0 else "normal")


def get_status(utilization: float) -> str:
    return "Breach" if utilization >= 100.0 else ("Warning" if utilization >= 80.0 else "Normal")


def get_filter_options(risk_rows: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Return sorted distinct options for each filter dimension."""
    df = pd.DataFrame(risk_rows)
    return {k: ["all", *sorted(df[k].astype(str).unique())] if k in df else ["all"] for k in FILTER_KEYS}


def filter_rows(rows: list[dict[str, Any]], filters: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Filter risk or trade rows by active dimension filters."""
    active = {k: v for k, v in (filters or {}).items() if k in FILTER_KEYS and v and v != "all"}
    if not active:
        return list(rows)
    return [r for r in rows if all(r.get(k) == v for k, v in active.items())]


def get_tick_count(risk_rows: list[dict[str, Any]]) -> int:
    """Return total number of distinct replay ticks."""
    return len({int(r["tick"]) for r in risk_rows})


def get_tick_time(risk_rows: list[dict[str, Any]], tick: int) -> str:
    """Return the display time string (e.g. '09:00') for a given tick."""
    return next((str(r["time"]) for r in risk_rows if int(r["tick"]) == tick), "--:--")


def aggregate_by(rows: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    """Aggregate EE, PFE, and limit by a grouping key ('counterparty' or 'product')."""
    if not rows:
        return []
    grouped = pd.DataFrame(rows).groupby(key, as_index=False)[["EE", "PFE", "limit"]].sum()
    grouped["utilization"] = grouped.apply(lambda r: calc_utilization(r["PFE"], r["limit"]), axis=1)
    grouped["status"] = grouped["utilization"].map(get_status)
    grouped["tone"] = grouped["utilization"].map(get_tone)
    grouped["headroom"] = grouped["limit"] - grouped["PFE"]
    return grouped.rename(columns={key: "name"}).sort_values("PFE", ascending=False).to_dict("records")


def compute_kpis(scoped_rows: list[dict[str, Any]], tick: int) -> dict[str, Any]:
    """Compute top-level KPI totals and prior-snapshot comparisons for a given tick."""
    df = pd.DataFrame(scoped_rows)
    cur = df[df["tick"] == tick] if not df.empty else df
    prev = df[df["tick"] == tick - 1] if not df.empty else df

    ee, pfe, limit, stress = (
        (float(cur["EE"].sum()), float(cur["PFE"].sum()), float(cur["limit"].sum()), float(cur["stressExposure"].sum()))
        if not cur.empty
        else (0.0, 0.0, 0.0, 0.0)
    )
    return {
        "has_data": not cur.empty,
        "EE": ee,
        "PFE": pfe,
        "limit": limit,
        "stressExposure": stress,
        "utilization": calc_utilization(pfe, limit),
        "stressUtilization": calc_utilization(stress, limit),
        "headroom": limit - pfe,
        "stressDelta": stress - pfe,
        "stressBreachBuckets": int((cur["stressExposure"] >= cur["limit"]).sum()) if not cur.empty else 0,
        "eeComparison": f"{format_signed_money(ee - float(prev['EE'].sum()))} vs prior snapshot" if not prev.empty else "Opening snapshot",
        "pfeComparison": f"{format_signed_money(pfe - float(prev['PFE'].sum()))} vs prior snapshot" if not prev.empty else "Opening snapshot",
    }


def compute_trend(scoped_rows: list[dict[str, Any]], tick: int) -> list[dict[str, Any]]:
    """Build intraday exposure & limit time series up to and including `tick`."""
    if not scoped_rows:
        return []
    df = pd.DataFrame(scoped_rows)
    hist = df[df["tick"] <= tick]
    if hist.empty:
        return []
    trend = hist.groupby(["tick", "time"], as_index=False)[["EE", "PFE", "limit"]].sum()
    return trend.rename(columns={"limit": "Limit"}).sort_values("tick").to_dict("records")


def compute_alerts(current_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return active warning/breach alerts (utilization >= 80%), sorted descending."""
    alerts = []
    for row in current_rows:
        util = calc_utilization(float(row["PFE"]), float(row["limit"]))
        if util >= 80.0:
            alerts.append({
                **row,
                "utilization": util,
                "status": get_status(util),
                "tone": get_tone(util),
                "name": f"{row['counterparty']} · {row['product']}",
            })
    return sorted(alerts, key=lambda r: r["utilization"], reverse=True)


def compute_trades(
    trade_rows: list[dict[str, Any]],
    filters: dict[str, str] | None,
    tick: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (cumulative_trades_to_tick, latest_trades_at_tick) in current filter scope."""
    cumulative = [r for r in filter_rows(trade_rows, filters) if int(r["tick"]) <= tick]
    return cumulative, [r for r in cumulative if int(r["tick"]) == tick]


def get_trade_window_label(tick: int, time_str: str) -> str:
    """Return the descriptive header for the simulated trade activity banner."""
    labels = {
        2: "09:15–09:30 · Risk-increasing bookings",
        4: "09:45–10:00 · Risk-reducing unwinds / hedges",
        6: "10:15–10:30 · Targeted limit remediation",
    }
    return labels.get(tick, f"Trade replay · {time_str}")


def compute_matrix(
    current_rows: list[dict[str, Any]],
    counterparties: list[str],
    products: list[str],
) -> dict[tuple[str, str], dict[str, Any]]:
    """Build a lookup map of (counterparty, product) -> bucket metrics + utilization/tone."""
    cp_set, prod_set = set(counterparties), set(products)
    matrix: dict[tuple[str, str], dict[str, Any]] = {}
    for row in current_rows:
        key = (str(row["counterparty"]), str(row["product"]))
        if key[0] in cp_set and key[1] in prod_set:
            util = calc_utilization(float(row["PFE"]), float(row["limit"]))
            matrix[key] = {**row, "utilization": util, "status": get_status(util), "tone": get_tone(util)}
    return matrix
