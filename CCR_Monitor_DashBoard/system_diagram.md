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

## Calculation Components

- **Risk & Aggregation Engine (`src/ccr_engine.py`)**:
  - **Filtering & Replay Metadata**:
    - `load_snapshot` — loads `data/ccr_snapshot.json`
    - `get_filter_options` — extracts distinct `region`, `sector`, `product`, and `counterparty` values
    - `filter_rows` — applies active dimension filters to risk and trade rows
    - `get_tick_count` / `get_tick_time` — resolves replay tick count and `HH:MM` timestamp
  - **Utilization & Thresholds**:
    - `calc_utilization` — computes `100.0 * PFE / limit`
    - `get_tone` / `get_status` — classifies utilization into `Normal` (`<80%`), `Warning` (`>=80%`), or `Breach` (`>=100%`)
  - **KPIs & Aggregations**:
    - `compute_kpis` — sums `EE`, `PFE`, `limit`, and `stressExposure` for the current `tick`; computes `utilization`, `stressUtilization`, `headroom`, `stressDelta`, `stressBreachBuckets`, and prior-snapshot deltas (`eeComparison`, `pfeComparison`)
    - `aggregate_by` — groups by `counterparty` or `product` with `pandas.groupby`, summing `EE`, `PFE`, and `limit` and deriving `utilization`, `status`, and `headroom`
    - `compute_trend` — aggregates `EE`, `PFE`, and `Limit` per `(tick, time)` up to the current `tick`
    - `compute_alerts` — filters active buckets with `utilization >= 80%` and sorts descending
    - `compute_trades` / `get_trade_window_label` — slices cumulative and latest-tick trades and labels booking/remediation windows
    - `compute_matrix` — builds the `(counterparty, product)` utilization lookup map
- **Inline Trade Banner Deltas (`src/components.py` → `render_trade_activity`)**:
  - Sums `deltaEE` and `deltaPFE` across `latest_trades` for the active tick's trade summary banner

