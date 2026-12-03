"""Unit tests for the CCR risk calculation engine and Plotly chart builder."""

from __future__ import annotations

import pytest

from src.ccr_engine import (
    aggregate_by,
    calc_utilization,
    compute_alerts,
    compute_kpis,
    compute_matrix,
    compute_trades,
    compute_trend,
    filter_rows,
    format_money,
    format_pct,
    format_signed_money,
    get_filter_options,
    get_status,
    get_tick_count,
    get_tick_time,
    get_tone,
    get_trade_window_label,
    load_snapshot,
)
from src.charts import build_intraday_trend_figure


@pytest.fixture(scope="module")
def snapshot() -> dict:
    return load_snapshot()


def test_snapshot_loads_expected_structure(snapshot: dict) -> None:
    assert snapshot["title"] == "Counterparty Credit Risk Monitor"
    risk_rows = snapshot["queries"]["risk"]["rows"]
    trade_rows = snapshot["queries"]["trades"]["rows"]
    assert len(risk_rows) == 960
    assert len(trade_rows) == 15
    assert get_tick_count(risk_rows) == 24
    assert get_tick_time(risk_rows, 0) == "09:00"
    assert get_tick_time(risk_rows, 23) == "14:45"


def test_formatting_and_thresholds() -> None:
    assert format_money(12.34) == "$12.3m"
    assert format_pct(85.24) == "85.2%"
    assert format_signed_money(7.0) == "+$7.0m"
    assert format_signed_money(-8.0) == "−$8.0m"

    assert calc_utilization(80.0, 100.0) == pytest.approx(80.0)
    assert calc_utilization(50.0, 0.0) == 0.0

    assert get_tone(79.9) == "normal"
    assert get_tone(80.0) == "watch"
    assert get_tone(99.9) == "watch"
    assert get_tone(100.0) == "breach"

    assert get_status(79.9) == "Normal"
    assert get_status(80.0) == "Warning"
    assert get_status(100.0) == "Breach"


def test_filter_options_and_filtering(snapshot: dict) -> None:
    risk_rows = snapshot["queries"]["risk"]["rows"]
    opts = get_filter_options(risk_rows)
    assert opts["region"][0] == "all"
    assert "EMEA" in opts["region"]
    assert len(opts["product"]) == 6  # 'all' + 5 products
    assert len(opts["counterparty"]) == 9  # 'all' + 8 counterparties

    emea = filter_rows(risk_rows, {"region": "EMEA", "sector": "all"})
    assert len(emea) > 0
    assert all(r["region"] == "EMEA" for r in emea)


def test_kpis_and_trend_at_tick_0_and_tick_2(snapshot: dict) -> None:
    risk_rows = snapshot["queries"]["risk"]["rows"]
    k0 = compute_kpis(risk_rows, 0)
    assert k0["has_data"] is True
    assert k0["eeComparison"] == "Opening snapshot"
    assert k0["pfeComparison"] == "Opening snapshot"
    assert k0["stressExposure"] > k0["PFE"]

    k2 = compute_kpis(risk_rows, 2)
    assert "vs prior snapshot" in k2["eeComparison"]
    assert "vs prior snapshot" in k2["pfeComparison"]

    trend = compute_trend(risk_rows, 4)
    assert len(trend) == 5
    assert [t["time"] for t in trend] == ["09:00", "09:15", "09:30", "09:45", "10:00"]

    fig = build_intraday_trend_figure(trend)
    assert len(fig.data) == 3
    assert [trace.name for trace in fig.data] == ["EE", "PFE", "Limit"]


def test_alerts_and_aggregations(snapshot: dict) -> None:
    risk_rows = snapshot["queries"]["risk"]["rows"]
    tick2_rows = [r for r in risk_rows if r["tick"] == 2]
    alerts = compute_alerts(tick2_rows)
    assert len(alerts) > 0
    assert all(a["utilization"] >= 80.0 for a in alerts)
    # Sorted descending
    utils = [a["utilization"] for a in alerts]
    assert utils == sorted(utils, reverse=True)

    cp_agg = aggregate_by(tick2_rows, "counterparty")
    prod_agg = aggregate_by(tick2_rows, "product")
    assert len(cp_agg) == 8
    assert len(prod_agg) == 5

    matrix = compute_matrix(tick2_rows, [c["name"] for c in cp_agg], [p["name"] for p in prod_agg])
    assert len(matrix) == 40


def test_trades_and_window_labels(snapshot: dict) -> None:
    trade_rows = snapshot["queries"]["trades"]["rows"]
    cum0, lat0 = compute_trades(trade_rows, None, 0)
    assert cum0 == []
    assert lat0 == []

    cum2, lat2 = compute_trades(trade_rows, None, 2)
    assert len(lat2) == 4
    assert len(cum2) == 4

    assert "Risk-increasing" in get_trade_window_label(2, "09:30")
    assert "Risk-reducing" in get_trade_window_label(4, "10:00")
    assert "Targeted limit remediation" in get_trade_window_label(6, "10:30")
    assert get_trade_window_label(1, "09:15") == "Trade replay · 09:15"
