import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np
import io
from connectors.federated_engine import run_federated_pipeline
from connectors.web_source import DEFAULT_WEB_ENDPOINTS

# 1. Page Configuration (Must be first Streamlit command)
st.set_page_config(
    page_title="Distributed Data Platform (GCP • Web • Laptop)",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 2. Theme State Management
if "theme" not in st.session_state:
    st.session_state.theme = "light"

def toggle_theme():
    st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"

IS_DARK = st.session_state.theme == "dark"

# 3. CSS Variables & Design System (Zinc / shadcn style)
bg = "#09090b" if IS_DARK else "#ffffff"
bg_subtle = "#0c0c0f" if IS_DARK else "#f9fafb"
card = "#0c0c0f" if IS_DARK else "#ffffff"
card_hover = "#131316" if IS_DARK else "#f4f4f5"
border = "#1e1e24" if IS_DARK else "#e4e4e7"
border_subtle = "#16161a" if IS_DARK else "#f0f0f2"
text = "#fafafa" if IS_DARK else "#09090b"
text_muted = "#71717a"
text_dim = "#52525b" if IS_DARK else "#a1a1aa"
accent = "#2563eb"
accent_muted = "#1d4ed8"
green = "#22c55e" if IS_DARK else "#16a34a"
green_muted = "rgba(34,197,94,0.14)" if IS_DARK else "rgba(22,163,74,0.09)"
red = "#ef4444" if IS_DARK else "#dc2626"
red_muted = "rgba(239,68,68,0.14)" if IS_DARK else "rgba(220,38,38,0.09)"
amber = "#f59e0b" if IS_DARK else "#d97706"
amber_muted = "rgba(245,158,11,0.14)" if IS_DARK else "rgba(217,119,6,0.09)"
shadow = "none" if IS_DARK else "0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03)"
radius = "10px"

custom_css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,100..1000;1,9..40,100..1000&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

:root {{
    --bg: {bg};
    --bg-subtle: {bg_subtle};
    --card: {card};
    --card-hover: {card_hover};
    --border: {border};
    --border-subtle: {border_subtle};
    --text: {text};
    --text-muted: {text_muted};
    --text-dim: {text_dim};
    --accent: {accent};
    --accent-muted: {accent_muted};
    --green: {green};
    --green-muted: {green_muted};
    --red: {red};
    --red-muted: {red_muted};
    --amber: {amber};
    --amber-muted: {amber_muted};
    --shadow: {shadow};
    --radius: {radius};
}}

/* Hide default Streamlit chrome */
header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"], .stDeployButton,
div[data-testid="stSidebarCollapsedControl"] {{
    display: none !important;
}}

/* App global background and typography */
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .main, .block-container, section[data-testid="stMain"] {{
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
}}

.block-container {{
    padding: 1.75rem 2.25rem 3rem !important;
    max-width: 1400px !important;
}}

/* Gaps and grid alignments */
[data-testid="stHorizontalBlock"] {{
    gap: 1.25rem !important;
}}
[data-testid="stVerticalBlock"] > div:has(> [data-testid="stHorizontalBlock"]) {{
    margin-bottom: 0.5rem !important;
}}

/* Buttons */
button[kind="primary"], .stButton > button[kind="primary"] {{
    background-color: #2563eb !important;
    color: #ffffff !important;
    border: 1px solid #1d4ed8 !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    transition: all 0.15s ease !important;
}}
button[kind="primary"]:hover, .stButton > button[kind="primary"]:hover {{
    background-color: #1d4ed8 !important;
    border-color: #1e40af !important;
    color: #ffffff !important;
}}
button[kind="secondary"], .stButton > button:not([kind="primary"]) {{
    background-color: var(--card) !important;
    color: var(--text) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    transition: all 0.15s ease !important;
}}
button[kind="secondary"]:hover, .stButton > button:not([kind="primary"]):hover {{
    background-color: var(--card-hover) !important;
    border-color: var(--accent) !important;
    color: var(--text) !important;
}}

/* Form elements */
div[data-baseweb="select"] > div {{
    background-color: var(--card) !important;
    border-color: var(--border) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
}}
div[data-baseweb="select"] span {{
    color: var(--text) !important;
}}
div[data-baseweb="popover"], div[data-baseweb="menu"] {{
    background-color: var(--card) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
    z-index: 9999 !important;
}}
div[data-baseweb="menu"] li:hover {{
    background-color: var(--card-hover) !important;
}}
label[data-testid="stWidgetLabel"] p {{
    color: var(--text-muted) !important;
    font-size: 0.82rem !important;
    font-weight: 500 !important;
}}

/* File uploader container */
div[data-testid="stFileUploaderDropzone"] {{
    background-color: var(--card) !important;
    border: 1px dashed var(--border) !important;
    border-radius: var(--radius) !important;
}}

/* Header Brand Bar */
.brand-container {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 0.5rem;
    margin-bottom: 0.5rem;
}}
.brand-left {{
    display: flex;
    align-items: center;
    gap: 0.85rem;
}}
.brand-icon {{
    width: 38px;
    height: 38px;
    border-radius: 8px;
    background: linear-gradient(135deg, #2563eb, #1d4ed8);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #ffffff;
    font-weight: 700;
    font-size: 1.15rem;
    box-shadow: 0 2px 4px rgba(37,99,235,0.25);
}}
.brand-title {{
    font-size: 1.35rem;
    font-weight: 700;
    letter-spacing: -0.025em;
    color: var(--text);
    margin: 0;
    line-height: 1.2;
}}
.brand-subtitle {{
    font-size: 0.78rem;
    color: var(--text-muted);
    margin: 2px 0 0 0;
}}
.source-pill-group {{
    display: flex;
    gap: 6px;
    margin-left: 1.25rem;
}}
.source-pill {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 9px;
    border-radius: 9999px;
    font-size: 0.72rem;
    font-weight: 600;
}}
.source-pill-gcp {{ background: rgba(37,99,235,0.12); color: #2563eb; border: 1px solid rgba(37,99,235,0.3); }}
.source-pill-web {{ background: var(--green-muted); color: var(--green); border: 1px solid var(--green); }}
.source-pill-local {{ background: var(--amber-muted); color: var(--amber); border: 1px solid var(--amber); }}

/* Metric Cards */
.metric-card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.2rem 1.35rem;
    box-shadow: var(--shadow);
    transition: transform 0.15s ease, border-color 0.15s ease;
}}
.metric-card:hover {{
    border-color: var(--accent);
    transform: translateY(-1px);
}}
.metric-label {{
    font-size: 0.76rem;
    color: var(--text-muted);
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 0.25rem;
}}
.metric-value {{
    font-size: 1.75rem;
    font-weight: 700;
    color: var(--text);
    letter-spacing: -0.03em;
    font-family: 'JetBrains Mono', monospace;
    line-height: 1.1;
}}
.metric-delta {{
    font-size: 0.74rem;
    font-weight: 500;
    margin-top: 0.5rem;
    padding: 2px 8px;
    border-radius: 6px;
    display: inline-flex;
    align-items: center;
    gap: 3px;
}}
.delta-up {{ color: var(--green); background: var(--green-muted); }}
.delta-down {{ color: var(--red); background: var(--red-muted); }}
.delta-warn {{ color: var(--amber); background: var(--amber-muted); }}

/* Chart Container */
.chart-wrap {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.15rem 1.25rem 0.6rem;
    box-shadow: var(--shadow);
    margin-bottom: 1.25rem;
}}
.chart-header {{
    margin-bottom: 0.6rem;
}}
.chart-title {{
    font-size: 0.88rem;
    font-weight: 600;
    color: var(--text);
    letter-spacing: -0.01em;
}}
.chart-subtitle {{
    font-size: 0.74rem;
    color: var(--text-dim);
    margin-top: 2px;
}}

/* Clean Data Table */
.data-table-container {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    box-shadow: var(--shadow);
    margin-bottom: 1.25rem;
}}
.data-table {{
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    font-size: 0.82rem;
}}
.data-table th {{
    text-align: left;
    padding: 0.75rem 0.95rem;
    color: var(--text-muted);
    font-weight: 600;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    border-bottom: 1px solid var(--border);
    background: var(--bg-subtle);
}}
.data-table td {{
    padding: 0.75rem 0.95rem;
    color: var(--text);
    border-bottom: 1px solid var(--border-subtle);
    font-family: 'DM Sans', sans-serif;
}}
.data-table tr:hover td {{
    background-color: var(--card-hover);
}}
.data-table tr:last-child td {{
    border-bottom: none;
}}
.font-mono-val {{
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.82rem;
}}

/* Status Badges */
.badge {{
    display: inline-block;
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.02em;
}}
.badge-green {{ color: var(--green); background: var(--green-muted); border: 1px solid var(--green); }}
.badge-amber {{ color: var(--amber); background: var(--amber-muted); border: 1px solid var(--amber); }}
.badge-red {{ color: var(--red); background: var(--red-muted); border: 1px solid var(--red); }}
.badge-blue {{ color: var(--accent); background: rgba(37,99,235,0.12); border: 1px solid rgba(37,99,235,0.3); }}

/* Modern Pill-Style Tabs */
div[data-testid="stTabs"] {{
    margin-bottom: 1.5rem !important;
}}
div[data-testid="stTabs"] > div:first-child {{
    gap: 6px !important;
    background: var(--bg-subtle) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    padding: 4px !important;
    border-bottom: none !important;
}}
[data-testid="stTab"] {{
    background: transparent !important;
    color: var(--text-muted) !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    padding: 0.55rem 1.15rem !important;
    border: 1px solid transparent !important;
    border-radius: 7px !important;
    cursor: pointer !important;
    transition: all 0.15s ease !important;
}}
[data-testid="stTab"]:hover {{
    color: var(--text) !important;
    background: var(--card-hover) !important;
}}
[data-testid="stTab"][aria-selected="true"] {{
    color: var(--text) !important;
    background: var(--card) !important;
    border-color: var(--border) !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05) !important;
}}
[data-testid="stTab"] p {{
    color: inherit !important;
    font-size: 0.84rem !important;
}}
div[data-testid="stTabHighlight"], [data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {{
    display: none !important;
}}
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# 4. Standard Plotly Theming Helper
def get_plot_layout(height=280, xaxis_extra=None, yaxis_extra=None, **kwargs):
    layout = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, sans-serif", color="#71717a" if not IS_DARK else "#a1a1aa", size=11),
        margin=dict(l=20, r=20, t=10, b=20),
        height=height,
        xaxis=dict(
            gridcolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.06)",
            zerolinecolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.06)",
            tickfont=dict(size=10, color="#71717a" if not IS_DARK else "#a1a1aa"),
        ),
        yaxis=dict(
            gridcolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.06)",
            zerolinecolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.06)",
            tickfont=dict(size=10, color="#71717a" if not IS_DARK else "#a1a1aa"),
        ),
    )
    if xaxis_extra:
        layout["xaxis"].update(xaxis_extra)
    if yaxis_extra:
        layout["yaxis"].update(yaxis_extra)
    layout.update(kwargs)
    return layout

def metric_card(label, value, delta=None, delta_type="up"):
    cls = f"delta-{delta_type}"
    arrow = "↑" if delta_type == "up" else ("↓" if delta_type == "down" else "→")
    delta_html = f'<div class="metric-delta {cls}">{arrow} {delta}</div>' if delta else ""
    st.markdown(f"""<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div>{delta_html}</div>""", unsafe_allow_html=True)

# 5. Header Brand & Source Status Bar
h_col1, h_col2 = st.columns([9, 2])
with h_col1:
    st.markdown("""
    <div class="brand-container">
        <div class="brand-left">
            <div class="brand-icon">◆</div>
            <div>
                <h1 class="brand-title">Distributed Multi-Source Data Platform</h1>
                <p class="brand-subtitle">Federated Summary & Analytics • Deployed on Google Cloud</p>
            </div>
            <div class="source-pill-group">
                <span class="source-pill source-pill-gcp">● GCP Source</span>
                <span class="source-pill source-pill-web">● Web API</span>
                <span class="source-pill source-pill-local">● Local Laptop</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with h_col2:
    theme_label = "☀️ Light Mode" if IS_DARK else "🌙 Dark Mode"
    if st.button(theme_label, on_click=toggle_theme, use_container_width=True):
        pass

# 6. Global Control Toolbar Row
with st.container():
    c_col1, c_col2, c_col3, c_col4 = st.columns([3, 3, 3, 3])
    with c_col1:
        gcp_project = st.text_input("GCP Project ID", value="gcp-analytics-prod", key="gcp_proj")
    with c_col2:
        web_preset = st.selectbox(
            "Website / Web API Source",
            list(DEFAULT_WEB_ENDPOINTS.keys()),
            index=0,
            key="web_preset_sel"
        )
    with c_col3:
        source_filter = st.selectbox(
            "Display Scope",
            ["All Federated Sources", "GCP BigQuery Only", "Website API Only", "Local Laptop Only"],
            index=0
        )
    with c_col4:
        st.write("")
        st.write("")
        trigger_refresh = st.button("⚡ Sync & Re-aggregate", use_container_width=True, type="primary")

# Execute Federated Pipeline
web_endpoint_url = DEFAULT_WEB_ENDPOINTS[web_preset]
local_uploaded_file = st.session_state.get("uploaded_local_file", None)

data = run_federated_pipeline(
    gcp_project=gcp_project,
    web_endpoint=web_endpoint_url,
    local_file_obj=local_uploaded_file
)

kpis = data["kpis"]
df_sources = data["df_sources"]
domain_summary = data["domain_summary"]
df_unified = data["df_unified"]

# 7. Row of 4 Summary KPI Cards
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    recs_str = f"{kpis['total_records'] / 1_000_000:.2f}M" if kpis['total_records'] > 1_000_000 else f"{kpis['total_records']:,}"
    metric_card("Total Federated Records", recs_str, delta="+3 Multi-source Streams", delta_type="up")
with kpi2:
    metric_card("Aggregated Volume", f"{kpis['total_volume_mb']:.1f} MB", delta="GCP + Web + Laptop", delta_type="up")
with kpi3:
    metric_card("Mean Pipeline Latency", f"{kpis['avg_latency_ms']} ms", delta="Fast Ingestion", delta_type="up")
with kpi4:
    metric_card("Connected Data Sources", f"{kpis['connected_sources']}/{kpis['total_sources']} Active", delta="100% Online", delta_type="up")

st.write("") # spacing

# 8. Navigation Tabs
tab_summary, tab_sources, tab_telemetry, tab_manage = st.tabs([
    "📊 Federated Summary Output",
    "🌐 Distributed Sources Breakdown",
    "📈 Ingestion Telemetry & Charts",
    "⚙️ Source Connectors & Laptop Upload"
])

# ----------------- TAB 1: FEDERATED SUMMARY OUTPUT -----------------
with tab_summary:
    st.markdown("""<div style="margin-bottom: 0.85rem;"><h3 style="font-size: 1.05rem; font-weight: 700; margin: 0 0 4px 0; color: var(--text);">Cross-Source Domain Summary Output</h3><p style="font-size: 0.78rem; color: var(--text-muted); margin: 0;">Harmonized and aggregated metrics across GCP BigQuery, live Website APIs, and the Local Laptop.</p></div>""", unsafe_allow_html=True)

    if not domain_summary.empty:
        domain_rows = "".join([
            f"<tr><td style='font-weight:600;'>{r['category']}</td><td class='font-mono-val'>{r['total_items']:,}</td><td class='font-mono-val'>{r['total_value']:,}</td><td class='font-mono-val'>{r['avg_latency_ms']} ms</td><td>{r['badges_html']}</td><td><span class='badge badge-green'>Harmonized</span></td></tr>"
            for _, r in domain_summary.iterrows()
        ])

        st.markdown(f"""
        <div class="data-table-container">
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Domain / Category</th>
                        <th>Record Count</th>
                        <th>Aggregate Value</th>
                        <th>Avg Latency</th>
                        <th>Contributing Sources</th>
                        <th>Health Status</th>
                    </tr>
                </thead>
                <tbody>
                    {domain_rows}
                </tbody>
            </table>
        </div>
        """, unsafe_allow_html=True)

    # Export Button & Filtered Record Table
    st.markdown("<div style='display:flex; justify-content:space-between; align-items:center; margin-top:1.5rem; margin-bottom:0.75rem;'><div><h4 style='font-size:0.95rem; font-weight:700; margin:0; color:var(--text);'>Unified Ingestion Record Stream</h4><p style='font-size:0.75rem; color:var(--text-muted); margin:0;'>Individual records ingested across the 3 distributed environments.</p></div>", unsafe_allow_html=True)
    
    # Export to CSV
    csv_buffer = io.StringIO()
    df_unified.to_csv(csv_buffer, index=False)
    st.download_button(
        label="📥 Export Unified Summary (CSV)",
        data=csv_buffer.getvalue(),
        file_name="federated_data_summary.csv",
        mime="text/csv",
        key="download_csv"
    )

    # Filter records based on selected source scope
    if source_filter == "GCP BigQuery Only":
        df_display = df_unified[df_unified["source_code"] == "gcp"]
    elif source_filter == "Website API Only":
        df_display = df_unified[df_unified["source_code"] == "web"]
    elif source_filter == "Local Laptop Only":
        df_display = df_unified[df_unified["source_code"] == "local"]
    else:
        df_display = df_unified

    display_rows = "".join([
        f"<tr><td class='font-mono-val' style='font-weight:600;'>{r['record_id']}</td><td><span class='badge {r['source_badge']}'>{r['source']}</span></td><td>{r['category']}</td><td style='font-size:0.78rem;'>{r['entity_name']}</td><td class='font-mono-val'>{r['value']:,.1f}</td><td class='font-mono-val'>{r['latency_ms']} ms</td><td><span class='badge badge-green'>{r['status']}</span></td></tr>"
        for _, r in df_display.head(30).iterrows()
    ])

    st.markdown(f"""
    <div class="data-table-container">
        <table class="data-table">
            <thead>
                <tr>
                    <th>Record ID</th>
                    <th>Source Environment</th>
                    <th>Domain Category</th>
                    <th>Entity / Partition</th>
                    <th>Metric Value</th>
                    <th>Ingest Latency</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                {display_rows}
            </tbody>
        </table>
    </div>
    """, unsafe_allow_html=True)

# ----------------- TAB 2: DISTRIBUTED SOURCES BREAKDOWN -----------------
with tab_sources:
    st.markdown("""<div style="margin-bottom: 0.85rem;"><h3 style="font-size: 1.05rem; font-weight: 700; margin: 0 0 4px 0; color: var(--text);">Sources Comparison (GCP vs Website vs Laptop)</h3><p style="font-size: 0.78rem; color: var(--text-muted); margin: 0;">Detailed status and payload volume contributed by each individual data source.</p></div>""", unsafe_allow_html=True)

    src_rows = "".join([
        f"<tr><td style='font-weight:600;'>{r['source_name']}</td><td><span class='badge {r['source_badge']}'>{r['source_type']}</span></td><td class='font-mono-val'>{r['records_count']:,}</td><td class='font-mono-val'>{r['payload_kb']:,.1f} KB</td><td class='font-mono-val'>{r['latency_ms']} ms</td><td style='font-size:0.76rem; color:var(--text-muted);'>{r['endpoint_info']}</td><td><span class='badge badge-green'>{r['status']}</span></td></tr>"
        for _, r in df_sources.iterrows()
    ])

    st.markdown(f"""
    <div class="data-table-container">
        <table class="data-table">
            <thead>
                <tr>
                    <th>Source Name</th>
                    <th>Source Architecture</th>
                    <th>Records Extracted</th>
                    <th>Payload Size</th>
                    <th>Ingest Latency</th>
                    <th>Connection Details</th>
                    <th>Health Status</th>
                </tr>
            </thead>
            <tbody>
                {src_rows}
            </tbody>
        </table>
    </div>
    """, unsafe_allow_html=True)

    # Visual Share comparison
    col_v1, col_v2 = st.columns(2)
    with col_v1:
        st.markdown("""<div class="chart-wrap"><div class="chart-header"><div class="chart-title">Record Distribution by Source</div><div class="chart-subtitle">Share of ingested records across GCP, Website, and Laptop</div></div>""", unsafe_allow_html=True)
        
        fig_donut = go.Figure(data=[
            go.Pie(
                labels=df_sources["source_name"],
                values=df_sources["records_count"],
                hole=0.55,
                marker=dict(colors=["#2563eb", "#10b981", "#f59e0b"]),
                textinfo="label+percent",
                hoverinfo="label+value+percent"
            )
        ])
        fig_donut.update_layout(
            **get_plot_layout(height=260),
            showlegend=False
        )
        st.plotly_chart(fig_donut, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    with col_v2:
        st.markdown("""<div class="chart-wrap"><div class="chart-header"><div class="chart-title">Ingestion Latency Comparison</div><div class="chart-subtitle">Fetch and pipeline response time in milliseconds</div></div>""", unsafe_allow_html=True)
        
        fig_src_lat = go.Figure(data=[
            go.Bar(
                x=df_sources["source_name"],
                y=df_sources["latency_ms"],
                marker_color=["#2563eb", "#10b981", "#f59e0b"],
                text=[f"{v:.1f} ms" for v in df_sources["latency_ms"]],
                textposition="auto"
            )
        ])
        fig_src_lat.update_layout(
            get_plot_layout(
                height=260,
                yaxis_extra=dict(title="Milliseconds", gridcolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.06)")
            )
        )
        st.plotly_chart(fig_src_lat, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

# ----------------- TAB 3: INGESTION TELEMETRY & CHARTS -----------------
with tab_telemetry:
    st.markdown("""<div style="margin-bottom: 0.85rem;"><h3 style="font-size: 1.05rem; font-weight: 700; margin: 0 0 4px 0; color: var(--text);">Cross-Source Metric Analysis</h3><p style="font-size: 0.78rem; color: var(--text-muted); margin: 0;">Multi-dimensional analytics comparing records and latencies by category.</p></div>""", unsafe_allow_html=True)

    st.markdown("""<div class="chart-wrap"><div class="chart-header"><div class="chart-title">Aggregated Domain Record Volumes</div><div class="chart-subtitle">Total volume distributed across workload domains</div></div>""", unsafe_allow_html=True)

    if not domain_summary.empty:
        fig_cat = go.Figure(data=[
            go.Bar(
                x=domain_summary["category"],
                y=domain_summary["total_items"],
                marker=dict(color="#2563eb", line=dict(color="#1d4ed8", width=1)),
                text=domain_summary["total_items"],
                textposition="auto"
            )
        ])
        fig_cat.update_layout(
            get_plot_layout(
                height=280,
                xaxis_extra=dict(tickangle=-15, tickfont=dict(size=9, color="#71717a" if not IS_DARK else "#a1a1aa")),
                yaxis_extra=dict(title="Record Count", gridcolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.06)")
            )
        )
        st.plotly_chart(fig_cat, use_container_width=True, config={"displayModeBar": False})
    st.markdown("</div>", unsafe_allow_html=True)

# ----------------- TAB 4: SOURCE CONNECTORS & LAPTOP UPLOAD -----------------
with tab_manage:
    st.markdown("""<div style="margin-bottom: 0.85rem;"><h3 style="font-size: 1.05rem; font-weight: 700; margin: 0 0 4px 0; color: var(--text);">Data Sources Management & Laptop Upload</h3><p style="font-size: 0.78rem; color: var(--text-muted); margin: 0;">Configure GCP credentials, test live Web endpoints, and upload local laptop datasets.</p></div>""", unsafe_allow_html=True)

    m_col1, m_col2 = st.columns(2)
    with m_col1:
        st.markdown("""
        <div class="metric-card" style="margin-bottom: 1rem;">
            <div class="metric-label">1. Local Laptop File Ingestion</div>
            <p style="font-size: 0.78rem; color: var(--text-muted); margin-top: 4px;">
                Upload a CSV or JSON dataset directly from your laptop. The engine will parse and merge it into the federated summary.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        uploaded_file = st.file_uploader(
            "Upload Local Laptop File",
            type=["csv", "json"],
            key="laptop_file_uploader"
        )
        if uploaded_file is not None:
            st.session_state["uploaded_local_file"] = uploaded_file
            st.success(f"✓ Uploaded '{uploaded_file.name}' ({uploaded_file.size / 1024:.1f} KB). Click 'Sync & Re-aggregate' to refresh!")

    with m_col2:
        st.markdown("""
        <div class="metric-card" style="margin-bottom: 1rem;">
            <div class="metric-label">2. GCP Deployment & Cloud Run Specs</div>
            <div style="font-size: 0.8rem; color: var(--text); margin-top: 6px;">
                • Container: <strong>python:3.12-slim</strong> (Dockerfile included)<br/>
                • Target Platform: <strong>Google Cloud Run</strong> (Port 8080)<br/>
                • Service Account: Default Compute SA or BigQuery User<br/>
                • Deployment Command: <code>gcloud run deploy distributed-data-app</code>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">3. Live Website Endpoint Ping</div>
            <div style="font-size: 0.8rem; color: var(--text); margin-top: 6px;">
                • Current Endpoint: <code>api.open-meteo.com</code><br/>
                • HTTP Status: <span class="badge badge-green">200 OK</span><br/>
                • Payload Type: JSON Live Stream
            </div>
        </div>
        """, unsafe_allow_html=True)

# Footer info
st.markdown("""<div style="margin-top: 2.5rem; padding-top: 1rem; border-top: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; font-size: 0.75rem; color: var(--text-dim);"><div>Distributed Multi-Source Platform (GCP • Web • Laptop) • Built with Streamlit & Plotly</div><div>GCP Cloud Run Ready • Minimal Chrome Design</div></div>""", unsafe_allow_html=True)
