"""Reusable Streamlit UI components for the Counterparty Credit Risk Monitor."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import streamlit as st

from src.ccr_engine import (
    compute_matrix,
    format_money,
    format_pct,
    format_signed_money,
    get_trade_window_label,
)
from src.charts import build_intraday_trend_figure


def set_filter(key: str, value: str) -> None:
    st.session_state[f"filter_{key}"] = value


def render_kpi_cards(kpis: dict[str, Any]) -> None:
    ok = kpis["has_data"]
    cards = [
        ("Expected exposure", format_money(kpis["EE"]) if ok else "—", kpis["eeComparison"],
         "Mean positive exposure at the 30-day horizon."),
        ("PFE Σ (95%)", format_money(kpis["PFE"]) if ok else "—", kpis["pfeComparison"],
         "Sum of standalone 95% PFE by product bucket, not joint quantile."),
        ("Stress exposure Σ", format_money(kpis["stressExposure"]) if ok else "—",
         f"+{format_money(kpis['stressDelta'])} vs base PFE" if ok else "—",
         "Illustrative adverse-market proxy: standalone PFE × product-specific stress multiplier. Not a repricing model."),
        ("Limit utilization", format_pct(kpis["utilization"]) if ok else "—",
         f"{format_money(kpis['headroom'])} headroom" if ok else "—",
         "PFE sum / allocated limits."),
        ("Stressed limit utilization", format_pct(kpis["stressUtilization"]) if ok else "—",
         f"{kpis['stressBreachBuckets']} buckets above limit under stress" if ok else "—",
         "Stress exposure Σ / unchanged allocated PFE limits. Indicative scenario comparison, not a binding limit test."),
    ]
    for col, (title, value, comp, desc) in zip(st.columns(5), cards):
        col.markdown(
            f'<div class="ccr-kpi-card">'
            f'<div class="ccr-kpi-title">{html.escape(title)}</div>'
            f'<div class="ccr-kpi-value">{html.escape(value)}</div>'
            f'<div class="ccr-kpi-comp">{html.escape(comp)}</div>'
            f'<div class="ccr-kpi-desc">{html.escape(desc)}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )


def render_chart_and_alerts(
    trend: list[dict[str, Any]],
    alerts: list[dict[str, Any]],
    active_filters: dict[str, str],
) -> None:
    chart_col, alert_col = st.columns([1.8, 1.0], gap="medium")
    with chart_col, st.container(border=True):
        st.markdown('<div class="ccr-panel-title">Intraday exposure &amp; limits · USD m</div>', unsafe_allow_html=True)
        st.plotly_chart(build_intraday_trend_figure(trend), use_container_width=True, config={"displayModeBar": False})

    with alert_col, st.container(border=True):
        st.markdown('<div class="ccr-panel-title">Live limit alerts</div>', unsafe_allow_html=True)
        breaches = sum(1 for a in alerts if a["status"] == "Breach")
        warnings = sum(1 for a in alerts if a["status"] == "Warning")
        st.markdown(
            f'<div class="ccr-alert-summary"><span class="ccr-badge breach">{breaches} breaches</span>'
            f'<span class="ccr-badge watch">{warnings} warnings</span>'
            f'<small style="color:#767676;font-size:11px;">≥100% / ≥80%</small></div>',
            unsafe_allow_html=True,
        )

        cp_f, prod_f = active_filters["counterparty"], active_filters["product"]
        if cp_f != "all" or prod_f != "all":
            s1, s2 = st.columns([1.6, 1.2])
            s1.caption(f"{cp_f if cp_f != 'all' else 'All counterparties'} · {prod_f if prod_f != 'all' else 'All products'}")
            if s2.button("× Clear alert selection", key="clear_alerts", use_container_width=True):
                set_filter("counterparty", "all")
                set_filter("product", "all")
                st.rerun()

        with st.container(height=230, border=False):
            if not alerts:
                st.caption("No active alerts in this selection.")
            for a in alerts:
                selected = cp_f == a["counterparty"] and prod_f == a["product"]
                badge = "🔴" if a["tone"] == "breach" else "🟡"
                label = f"{badge} **{a['counterparty']}** ({a['product']} · {a['time']}) — **{format_pct(a['utilization'])}** {a['status']}"
                if st.button(label, key=f"alert_{a['counterparty']}_{a['product']}",
                             type="primary" if selected else "secondary", use_container_width=True):
                    set_filter("counterparty", "all" if selected else a["counterparty"])
                    set_filter("product", "all" if selected else a["product"])
                    st.rerun()


def render_trade_activity(
    tick: int,
    current_time: str,
    cumulative_trades: list[dict[str, Any]],
    latest_trades: list[dict[str, Any]],
    active_filters: dict[str, str],
) -> None:
    st.markdown('<div class="ccr-section-heading">Simulated trade activity</div>', unsafe_allow_html=True)
    delta_ee = sum(float(t["deltaEE"]) for t in latest_trades)
    delta_pfe = sum(float(t["deltaPFE"]) for t in latest_trades)
    st.markdown(
        f'<div class="ccr-trade-banner"><b>{html.escape(get_trade_window_label(tick, current_time))}</b>'
        f'<span>{len(latest_trades)} new trades · Δ EE {html.escape(format_signed_money(delta_ee))} · Δ PFE Σ {html.escape(format_signed_money(delta_pfe))}</span></div>'
        f'<div class="ccr-scope"><span>Trades enter at the next 15-minute snapshot and their illustrative exposure impacts persist; limits are unchanged. Notional is not exposure. All values in USD millions.</span></div>',
        unsafe_allow_html=True,
    )

    with st.expander("Executed trade ledger", expanded=False):
        st.caption(f"{len(cumulative_trades)} trades · cumulative to {current_time}")
        if not cumulative_trades:
            st.caption("No trades booked yet in this selection. Resume replay or advance to 09:30.")
            return
        rev_trades = list(reversed(cumulative_trades))
        t_df = pd.DataFrame([
            {
                "Trade time": t["time"], "Counterparty": t["counterparty"], "Product": t["product"],
                "Action": t["action"], "Notional": format_money(float(t["notional"])),
                "Δ EE": format_signed_money(float(t["deltaEE"])), "Δ PFE Σ": format_signed_money(float(t["deltaPFE"])),
            }
            for t in rev_trades
        ])
        t_ev = st.dataframe(t_df, key="df_trades", hide_index=True, use_container_width=True, on_select="rerun", selection_mode="single-row")
        if t_ev and t_ev.selection and t_ev.selection.rows:
            chosen = rev_trades[t_ev.selection.rows[0]]
            if active_filters["counterparty"] != chosen["counterparty"] or active_filters["product"] != chosen["product"]:
                set_filter("counterparty", chosen["counterparty"])
                set_filter("product", chosen["product"])
                st.rerun()


def render_register_table(rows: list[dict[str, Any]], key_prefix: str, filter_key: str) -> None:
    active_val = st.session_state[f"filter_{filter_key}"]
    c1, c2 = st.columns([4, 1.4])
    c1.caption(f"Selected: **{active_val}**" if active_val != "all" else f"All {filter_key}s in scope · click a row to drill down")
    if active_val != "all" and c2.button(f"× Clear {filter_key} selection", key=f"clear_{key_prefix}", use_container_width=True):
        set_filter(filter_key, "all")
        st.rerun()

    sorted_rows = sorted(rows, key=lambda r: r["utilization"], reverse=True)
    if not sorted_rows:
        st.info("No rows in current filter selection.")
        return

    df = pd.DataFrame([
        {
            "Name": r["name"], "EE": round(r["EE"], 1), "PFE Σ": round(r["PFE"], 1),
            "Limit": round(r["limit"], 1), "Utilization": round(r["utilization"], 1),
            "Headroom": round(r["headroom"], 1), "Status": r["status"],
        }
        for r in sorted_rows
    ])
    event = st.dataframe(
        df, key=f"df_{key_prefix}", hide_index=True, use_container_width=True,
        on_select="rerun", selection_mode="single-row",
        column_config={
            "Name": st.column_config.TextColumn("Name", width="medium"),
            "EE": st.column_config.NumberColumn("EE", format="$%.1fm"),
            "PFE Σ": st.column_config.NumberColumn("PFE Σ", format="$%.1fm"),
            "Limit": st.column_config.NumberColumn("Limit", format="$%.1fm"),
            "Utilization": st.column_config.ProgressColumn("Utilization", format="%.1f%%", min_value=0, max_value=120),
            "Headroom": st.column_config.NumberColumn("Headroom", format="$%.1fm"),
            "Status": st.column_config.TextColumn("Status", width="small"),
        },
    )
    if event and event.selection and event.selection.rows:
        chosen = sorted_rows[event.selection.rows[0]]["name"]
        if chosen != active_val:
            set_filter(filter_key, chosen)
            st.rerun()


def render_matrix(current_rows: list[dict[str, Any]], cp_agg: list[dict[str, Any]], prod_agg: list[dict[str, Any]]) -> None:
    active_cp, active_prod = st.session_state.filter_counterparty, st.session_state.filter_product
    c1, c2 = st.columns([4, 1.4])
    c1.caption(f"{active_cp if active_cp != 'all' else 'All counterparties'} · {active_prod if active_prod != 'all' else 'All products'}")
    if (active_cp != "all" or active_prod != "all") and c2.button("× Clear matrix selection", key="clear_matrix", use_container_width=True):
        set_filter("counterparty", "all")
        set_filter("product", "all")
        st.rerun()

    if not cp_agg or not prod_agg:
        st.info("No matrix buckets in current filter selection.")
        return

    cp_names, prod_names = [c["name"] for c in cp_agg], [p["name"] for p in prod_agg]
    matrix_map = compute_matrix(current_rows, cp_names, prod_names)
    widths = [1.8, *[1.0] * len(prod_names)]

    hdr = st.columns(widths)
    hdr[0].markdown("**Counterparty**")
    for i, pname in enumerate(prod_names):
        hdr[i + 1].markdown(f"**{pname}**")

    icons = {"breach": "🔴 ", "watch": "🟡 ", "normal": "🟢 "}
    for cp in cp_names:
        cols = st.columns(widths)
        cols[0].markdown(f"<div style='padding-top:6px;font-weight:600;font-size:13px'>{html.escape(cp)}</div>", unsafe_allow_html=True)
        for i, prod in enumerate(prod_names):
            cell = matrix_map.get((cp, prod))
            with cols[i + 1]:
                if not cell:
                    st.markdown("<div style='text-align:center;color:#999;padding-top:6px'>—</div>", unsafe_allow_html=True)
                    continue
                selected = active_cp == cp and active_prod == prod
                tip = f"{format_money(cell['PFE'])} PFE / {format_money(cell['limit'])} limit · {'Click to clear' if selected else 'Click to select'}"
                if st.button(f"{icons[cell['tone']]}{format_pct(cell['utilization'])}", key=f"mtx_{cp}_{prod}",
                             type="primary" if selected else "secondary", help=tip, use_container_width=True):
                    set_filter("counterparty", "all" if selected else cp)
                    set_filter("product", "all" if selected else prod)
                    st.rerun()
    st.caption("Click a cell to drill into an exposure bucket. Click it again or clear the matrix selection to deselect it.")


def render_sources(snapshot: dict[str, Any]) -> None:
    with st.expander("Sources, Metric Definitions & Methodology", expanded=False):
        src = snapshot["queries"]["risk"]["source"]
        st.markdown(f"**Source:** {src['label']}\n\n#### Metric Definitions")
        for m in src.get("metricDefinitions", []):
            st.markdown(f"- **{m['label']}**: {m['definition']}")
        st.markdown("#### Evidence Flow")
        for ev in src.get("evidenceFlow", []):
            st.markdown(f"- **{ev['title']}**: {ev['detail']}")
        st.markdown("#### Calculation Methods")
        for method in snapshot["queries"]["risk"].get("methods", []):
            st.code(method["code"], language=method.get("language", "text"))
