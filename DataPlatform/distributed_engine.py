"""
Distributed Data Engine Simulator & Aggregator
Simulates distributed data platform tasks, partition distribution, worker node telemetry,
and summary data aggregations.
"""

import time
import random
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

REGIONS = ["us-central1", "us-east4", "europe-west1", "asia-east1"]
DOMAINS = [
    "Financial Transactions",
    "Customer Clickstream",
    "IoT Sensor Telemetry",
    "Supply Chain Inventory",
    "Product Catalog Sync",
    "Auth & Audit Events"
]

def generate_cluster_state(num_workers=8, num_partitions=24, seed=None):
    if seed is not None:
        np.random.seed(seed)
        random.seed(seed)
    
    # 1. Generate Worker Nodes
    workers = []
    for i in range(1, num_workers + 1):
        region = REGIONS[(i - 1) % len(REGIONS)]
        zone = f"{region}-{'a' if i % 2 == 1 else 'b'}"
        cpu = round(random.uniform(28.0, 88.5), 1)
        mem = round(random.uniform(35.0, 82.0), 1)
        status = "Healthy" if cpu < 85 else "High Load"
        status_badge = "badge-green" if status == "Healthy" else "badge-amber"
        
        workers.append({
            "worker_id": f"worker-node-{i:02d}",
            "zone": zone,
            "region": region,
            "cpu_percent": cpu,
            "mem_percent": mem,
            "status": status,
            "status_badge": status_badge,
            "active_tasks": random.randint(2, 8),
            "assigned_partitions": []
        })
    
    # 2. Generate Partitions & assign to workers
    partitions = []
    now = datetime.now()
    
    for p in range(1, num_partitions + 1):
        domain = DOMAINS[(p - 1) % len(DOMAINS)]
        worker_idx = (p - 1) % num_workers
        worker = workers[worker_idx]
        worker["assigned_partitions"].append(f"p-{p:03d}")
        
        records = random.randint(350_000, 1_450_000)
        volume_mb = round(records * random.uniform(0.0007, 0.0012), 2)
        latency_ms = round(random.uniform(42.0, 165.0), 1)
        error_count = random.choices([0, 1, 2, 5], weights=[85, 10, 4, 1])[0]
        
        if error_count == 0:
            part_status = "Synced"
            badge = "badge-green"
        elif error_count < 3:
            part_status = "Degraded"
            badge = "badge-amber"
        else:
            part_status = "Warning"
            badge = "badge-red"
            
        partitions.append({
            "partition_id": f"part-{p:03d}",
            "domain": domain,
            "worker_id": worker["worker_id"],
            "zone": worker["zone"],
            "records": records,
            "volume_mb": volume_mb,
            "latency_ms": latency_ms,
            "error_count": error_count,
            "status": part_status,
            "status_badge": badge,
            "updated_at": (now - timedelta(seconds=random.randint(5, 180))).strftime("%b %d, %Y %H:%M:%S")
        })
        
    df_partitions = pd.DataFrame(partitions)
    df_workers = pd.DataFrame(workers)
    
    # 3. Domain Summary Aggregations
    domain_summary = df_partitions.groupby("domain").agg(
        total_records=pd.NamedAgg(column="records", aggfunc="sum"),
        total_volume_mb=pd.NamedAgg(column="volume_mb", aggfunc="sum"),
        avg_latency_ms=pd.NamedAgg(column="latency_ms", aggfunc="mean"),
        p95_latency_ms=pd.NamedAgg(column="latency_ms", aggfunc=lambda x: np.percentile(x, 95)),
        total_errors=pd.NamedAgg(column="error_count", aggfunc="sum"),
        partition_count=pd.NamedAgg(column="partition_id", aggfunc="count")
    ).reset_index()
    
    domain_summary["avg_latency_ms"] = domain_summary["avg_latency_ms"].round(1)
    domain_summary["p95_latency_ms"] = domain_summary["p95_latency_ms"].round(1)
    domain_summary["total_volume_gb"] = (domain_summary["total_volume_mb"] / 1024).round(2)
    domain_summary["throughput_ops"] = (domain_summary["total_records"] / 60).round(0).astype(int)
    
    # Status per domain
    def get_domain_status(row):
        if row["total_errors"] == 0:
            return ("Optimal", "badge-green")
        elif row["total_errors"] <= 2:
            return ("Nominal", "badge-blue")
        else:
            return ("Attention", "badge-amber")
            
    statuses = [get_domain_status(r) for _, r in domain_summary.iterrows()]
    domain_summary["status"] = [s[0] for s in statuses]
    domain_summary["status_badge"] = [s[1] for s in statuses]
    
    # Overall KPIs
    total_records = int(df_partitions["records"].sum())
    total_volume_gb = round(df_partitions["volume_mb"].sum() / 1024, 2)
    overall_avg_latency = round(df_partitions["latency_ms"].mean(), 1)
    overall_p99_latency = round(np.percentile(df_partitions["latency_ms"], 99), 1)
    total_throughput = int(total_records / 60)
    healthy_workers = sum(1 for w in workers if w["status"] == "Healthy")
    
    # 4. Generate Time Series Trend (last 20 intervals)
    time_series = []
    base_time = now - timedelta(minutes=20)
    for m in range(20):
        t = base_time + timedelta(minutes=m)
        t_records = int(total_throughput * (1 + 0.12 * np.sin(m / 2.5) + random.uniform(-0.04, 0.05)))
        t_latency = round(overall_avg_latency + 6 * np.cos(m / 3.0) + random.uniform(-2, 3), 1)
        t_errors = max(0, int(random.gauss(1.2, 1.0)))
        time_series.append({
            "timestamp": t.strftime("%H:%M:%S"),
            "throughput": t_records,
            "avg_latency": t_latency,
            "errors": t_errors
        })
    df_timeline = pd.DataFrame(time_series)
    
    return {
        "kpis": {
            "total_records": total_records,
            "total_volume_gb": total_volume_gb,
            "avg_latency": overall_avg_latency,
            "p99_latency": overall_p99_latency,
            "throughput_rec_sec": total_throughput,
            "healthy_workers": healthy_workers,
            "total_workers": num_workers,
            "total_partitions": num_partitions
        },
        "df_partitions": df_partitions,
        "df_workers": df_workers,
        "domain_summary": domain_summary,
        "df_timeline": df_timeline
    }

