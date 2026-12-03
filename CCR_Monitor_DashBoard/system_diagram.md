# Dashboard Project System Diagram

```mermaid
flowchart TD
    Data["data/ccr_snapshot.json - 960 risk rows, 15 trade rows, metadata"] --> Engine["src/ccr_engine.py - load, filter, KPIs, trend, alerts, matrix"]
    Engine --> App["app.py - session state, 5s replay loop, orchestration"]
    Engine --> Charts["src/charts.py - Plotly figure builder"]
    CSS["src/styles.css - layout and card styling"] --> App
    App --> Components["src/components.py - UI sections and interactive drilldowns"]
    Charts --> Components
    Components --> Browser["Streamlit Web UI"]
```

## Streamlit Components

- **Page & Styling (`app.py`, `src/styles.css`)**:
  - `st.set_page_config` — wide layout (`Counterparty Credit Risk Monitor`)
  - `@st.cache_data` — caches loaded snapshot (`get_snapshot`) and CSS (`get_css`)
  - `st.session_state` — stores `tick`, `playing`, `last_tick_ts`, and `filter_{region,sector,product,counterparty}`
- **Live Replay & Filters (`app.py`)**:
  - `@st.fragment(run_every=5)` — auto-advances `tick` every 5 seconds when `playing` is `True`
  - `st.columns` + `st.button` — replay controls (`▶ Resume` / `Ⅱ Pause`, `Next snapshot →`, `Restart`)
  - `st.selectbox` (×4) — `Region`, `Counterparty type`, `Product`, `Counterparty` filters
- **KPIs & Alerts (`src/components.py`)**:
  - `st.columns(5)` + `st.markdown` — 5 KPI cards (`Expected exposure`, `PFE Σ (95%)`, `Stress exposure Σ`, `Limit utilization`, `Stressed limit utilization`)
  - `st.container(border=True)` & scrollable `st.container(height=230)` — Live limit alerts panel with clickable `st.button` items (`🔴` Breach / `🟡` Warning) and `× Clear alert selection`
- **Trade Activity & Risk Registers (`src/components.py`)**:
  - `st.expander("Executed trade ledger")` + `st.dataframe(..., on_select="rerun", selection_mode="single-row")` — cumulative trades with row-click filtering
  - `st.expander("Counterparty risk register · USD m")` & `st.expander("Product risk register · USD m")` — `st.dataframe` with `st.column_config.ProgressColumn` for utilization and row-click drilldown
  - `st.expander("Counterparty × product · limit utilization")` — clickable `st.button` matrix grid for `(counterparty, product)` drilldown
  - `st.expander("Sources, Metric Definitions & Methodology")` — `st.markdown` & `st.code` documentation

## Plotly Components

- **Intraday Exposure & Limits Chart (`src/charts.py` → `build_intraday_trend_figure`, rendered in `src/components.py` via `st.plotly_chart`)**:
  - `plotly.graph_objects.Figure` — single-panel time-series chart (`height=290`, `hovermode="x unified"`, `rangemode="tozero"`, `$Xm` y-axis formatting)
  - `go.Scatter` traces (3 series):
    - `EE` (`#237e95`) — Expected Exposure
    - `PFE` (`#345b9d`) — Standalone PFE Σ (95%)
    - `Limit` (`#a2aebc`) — Allocated PFE Limit
  - Rendered with `st.plotly_chart(..., use_container_width=True, config={"displayModeBar": False})`
