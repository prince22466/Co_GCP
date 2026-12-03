"""Counterparty Credit Risk Monitor — Streamlit & Plotly Dashboard."""

from __future__ import annotations

import html
import time
from pathlib import Path

import streamlit as st

from src.ccr_engine import (
    FILTER_KEYS,
    aggregate_by,
    compute_alerts,
    compute_kpis,
    compute_trades,
    compute_trend,
    filter_rows,
    get_filter_options,
    get_tick_count,
    get_tick_time,
    load_snapshot,
)
from src.components import (
    render_chart_and_alerts,
    render_kpi_cards,
    render_matrix,
    render_register_table,
    render_sources,
    render_trade_activity,
)

st.set_page_config(
    page_title="Counterparty Credit Risk Monitor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CSS_PATH = Path(__file__).resolve().parent / "src" / "styles.css"


@st.cache_data
def get_snapshot() -> dict:
    return load_snapshot()


@st.cache_data
def get_css() -> str:
    return f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>"


def init_state() -> None:
    defaults = {"tick": 0, "playing": False, "last_tick_ts": time.monotonic()}
    defaults.update({f"filter_{k}": "all" for k in FILTER_KEYS})
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def main() -> None:
    st.markdown(get_css(), unsafe_allow_html=True)
    init_state()

    snapshot = get_snapshot()
    risk_rows = snapshot["queries"]["risk"]["rows"]
    trade_rows = snapshot["queries"]["trades"]["rows"]
    total_ticks = get_tick_count(risk_rows) or 24

    if st.session_state.playing:
        @st.fragment(run_every=5)
        def _replay_heartbeat() -> None:
            now = time.monotonic()
            if st.session_state.playing and (now - st.session_state.last_tick_ts) >= 4.5:
                st.session_state.tick = (st.session_state.tick + 1) % total_ticks
                st.session_state.last_tick_ts = now
                st.rerun(scope="app")
        _replay_heartbeat()

    tick, playing = st.session_state.tick, st.session_state.playing
    current_time = get_tick_time(risk_rows, tick)

    st.markdown('<h1 class="ccr-header-title">Counterparty Credit Risk Monitor</h1>', unsafe_allow_html=True)

    # Live Replay Toolbar
    tb_left, tb_right = st.columns([2.2, 1.5])
    dot_cls = "ccr-dot pulse" if playing else "ccr-dot"
    tb_left.markdown(
        f'<div class="ccr-toolbar"><div class="ccr-live"><span class="{dot_cls}"></span>'
        f'<b>{"LIVE REPLAY" if playing else "PAUSED"}</b>'
        f'<span>26 Nov 2026 · {html.escape(current_time)} CET · Simulated data</span></div></div>',
        unsafe_allow_html=True,
    )
    with tb_right:
        b1, b2, b3 = st.columns(3)
        if b1.button("Ⅱ Pause" if playing else "▶ Resume", use_container_width=True):
            st.session_state.playing = not playing
            st.session_state.last_tick_ts = time.monotonic()
            st.rerun()
        if b2.button("Next snapshot →", use_container_width=True):
            st.session_state.playing = False
            st.session_state.tick = (tick + 1) % total_ticks
            st.rerun()
        if b3.button("Restart", use_container_width=True):
            st.session_state.playing = False
            st.session_state.tick = 0
            st.rerun()

    # Filters
    options = get_filter_options(risk_rows)
    filter_labels = [("region", "Region"), ("sector", "Counterparty type"), ("product", "Product"), ("counterparty", "Counterparty")]
    for col, (fkey, flabel) in zip(st.columns(4), filter_labels):
        col.selectbox(flabel, options=options[fkey], key=f"filter_{fkey}", format_func=lambda v: "All" if v == "all" else v)

    # Scoped metrics & aggregations
    active_filters = {k: st.session_state[f"filter_{k}"] for k in FILTER_KEYS}
    scoped = filter_rows(risk_rows, active_filters)
    current_rows = [r for r in scoped if int(r["tick"]) == tick]
    cp_agg = aggregate_by(current_rows, "counterparty")
    prod_agg = aggregate_by(current_rows, "product")
    cumulative_trades, latest_trades = compute_trades(trade_rows, active_filters, tick)

    st.markdown(
        '<div class="ccr-scope"><span>30-day exposure horizon · USD millions · PFE confidence 95%</span>'
        '<span>PFE Σ = sum of standalone PFEs; not a joint portfolio quantile.</span></div>',
        unsafe_allow_html=True,
    )
    render_kpi_cards(compute_kpis(scoped, tick))
    st.markdown(
        '<div class="ccr-scope"><span>Illustrative adverse-market stress: IRS +35%, FX +25%, equity options +60%, CDS +50%, repo +20% applied to standalone PFE. No trade repricing or portfolio netting.</span></div>',
        unsafe_allow_html=True,
    )

    render_chart_and_alerts(compute_trend(scoped, tick), compute_alerts(current_rows), active_filters)
    render_trade_activity(tick, current_time, cumulative_trades, latest_trades, active_filters)

    st.markdown('<div class="ccr-section-heading">Counterparty limits &amp; headroom</div>', unsafe_allow_html=True)
    with st.expander("Counterparty risk register · USD m", expanded=False):
        render_register_table(cp_agg, "cp_register", "counterparty")
    with st.expander("Product risk register · USD m", expanded=False):
        render_register_table(prod_agg, "prod_register", "product")
    with st.expander("Counterparty × product · limit utilization", expanded=False):
        render_matrix(current_rows, cp_agg, prod_agg)

    render_sources(snapshot)


if __name__ == "__main__":
    main()
