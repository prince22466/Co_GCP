# Distributed Data Engine Explorer

A modern, high-performance distributed data analytics application built with **Streamlit**, **Plotly**, and **Python**. It models a multi-node distributed data compute cluster (e.g., BigQuery / Spark / Dataproc execution platform) and aggregates partition telemetry, throughput rates, latency percentiles, and domain summaries.

---

## Features

- **Summary Aggregations**:
  - Live Map-Reduce dataset summary output grouped by workload domains (Financial Transactions, Clickstream, IoT Telemetry, Inventory, etc.).
  - P95 and Average task execution latency comparisons.
  - High-precision KPI cards for Total Records, Distributed Volume, Cluster Throughput, and Node Health.
- **Cluster Topology & Node Telemetry**:
  - Worker node resource breakdown (CPU and Memory load against capacity).
  - Shard-to-node assignment distribution and node status badges.
- **Throughput & Latency Trend**:
  - 20-minute time-series analysis of streaming throughput waves and latency spikes.
- **Partition Diagnostic Inspector**:
  - Drill-down inspector for individual shards with simulated driver/worker logs.
- **Zinc Design System**:
  - Modern card-based UI adhering to shadcn/Zinc aesthetics.
  - Full Light Mode and Dark Mode support with seamless theme toggle.
  - Minimal chrome with default framework toolbars hidden.

---

## Quickstart

### 1. Prerequisites
- Python 3.10+
- Virtual environment (`.venv`)

### 2. Run the Application

```bash
# Activate virtual environment
.\.venv\Scripts\activate

# Run the Streamlit data app
streamlit run app.py
```

Open your browser to `http://localhost:8501`.

---

## File Structure

- `app.py`: Main dashboard application with custom Zinc CSS, KPI metrics, Plotly visualizations, and tabbed navigation.
- `distributed_engine.py`: Distributed engine simulator generating cluster nodes, partition shards, and domain aggregations.
- `requirements.txt`: Frozen project dependencies (`streamlit`, `plotly`, `pandas`, `numpy`).

