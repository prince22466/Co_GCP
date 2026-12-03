"""
Federated Multi-Source Aggregation Engine
Ingests and unifies distributed data from:
1. GCP (BigQuery / Cloud Storage)
2. Website (Public REST API / Live Web Stream)
3. Local Laptop (Client file upload / local storage)
And produces consolidated summary outputs and cross-source telemetry.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from connectors.gcp_source import fetch_gcp_data
from connectors.web_source import fetch_web_data
from connectors.local_source import fetch_local_data

def run_federated_pipeline(
    gcp_project="gcp-analytics-prod",
    gcp_dataset="lakehouse_federated",
    web_endpoint=None,
    local_file_obj=None,
    num_gcp_partitions=12,
    seed=42
):
    # 1. Ingest from 3 distributed sources
    gcp_res = fetch_gcp_data(
        project_id=gcp_project,
        dataset=gcp_dataset,
        num_partitions=num_gcp_partitions,
        seed=seed
    )
    
    web_res = fetch_web_data(endpoint_url=web_endpoint)
    local_res = fetch_local_data(file_obj_or_path=local_file_obj)
    
    df_gcp = gcp_res["df"]
    df_web = web_res["df"]
    df_local = local_res["df"]
    
    # 2. Harmonize into unified DataFrame
    dfs = [df for df in [df_gcp, df_web, df_local] if not df.empty]
    df_unified = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()
    
    # 3. Compute Source-level Contribution & Health Summary
    sources_summary = [
        {
            "source_name": "Google Cloud Platform",
            "source_type": "GCP BigQuery / GCS",
            "source_badge": "badge-blue",
            "status": gcp_res["status"],
            "records_count": gcp_res["records_count"],
            "payload_kb": gcp_res["payload_kb"],
            "latency_ms": gcp_res["latency_ms"],
            "endpoint_info": f"Project: {gcp_project} | Dataset: {gcp_dataset}"
        },
        {
            "source_name": "Website / Web API",
            "source_type": "External REST API",
            "source_badge": "badge-green",
            "status": web_res["status"],
            "records_count": web_res["records_count"],
            "payload_kb": web_res["payload_kb"],
            "latency_ms": web_res["latency_ms"],
            "endpoint_info": web_endpoint or "api.open-meteo.com (Live Weather/IoT)"
        },
        {
            "source_name": "Local Laptop",
            "source_type": "Client File Ingestion",
            "source_badge": "badge-amber",
            "status": local_res["status"],
            "records_count": local_res["records_count"],
            "payload_kb": local_res["payload_kb"],
            "latency_ms": local_res["latency_ms"],
            "endpoint_info": local_res["file_name"]
        }
    ]
    df_sources = pd.DataFrame(sources_summary)
    
    # Overall KPIs
    total_records = int(df_sources["records_count"].sum())
    total_volume_mb = round(df_sources["payload_kb"].sum() / 1024, 2)
    avg_pipeline_latency = round(df_sources["latency_ms"].mean(), 1)
    connected_sources = sum(1 for s in sources_summary if "error" not in s["status"].lower() and "offline" not in s["status"].lower())
    
    # 4. Cross-Source Domain Summary Output (Consolidated Aggregation)
    if not df_unified.empty:
        domain_summary = df_unified.groupby("category").agg(
            total_items=pd.NamedAgg(column="record_id", aggfunc="count"),
            avg_latency_ms=pd.NamedAgg(column="latency_ms", aggfunc="mean"),
            sources_present=pd.NamedAgg(column="source_code", aggfunc=lambda x: ", ".join(sorted(set(x)))),
            total_value=pd.NamedAgg(column="value", aggfunc="sum")
        ).reset_index()
        domain_summary["avg_latency_ms"] = domain_summary["avg_latency_ms"].round(1)
        domain_summary["total_value"] = domain_summary["total_value"].round(2)
        
        def format_sources_badge(src_str):
            badges = []
            if "gcp" in src_str:
                badges.append("<span class='badge badge-blue'>GCP</span>")
            if "web" in src_str:
                badges.append("<span class='badge badge-green'>Web</span>")
            if "local" in src_str:
                badges.append("<span class='badge badge-amber'>Laptop</span>")
            return " ".join(badges)
            
        domain_summary["badges_html"] = domain_summary["sources_present"].apply(format_sources_badge)
    else:
        domain_summary = pd.DataFrame()
        
    return {
        "kpis": {
            "total_records": total_records,
            "total_volume_mb": total_volume_mb,
            "avg_latency_ms": avg_pipeline_latency,
            "connected_sources": connected_sources,
            "total_sources": 3
        },
        "df_sources": df_sources,
        "domain_summary": domain_summary,
        "df_unified": df_unified,
        "gcp_meta": gcp_res,
        "web_meta": web_res,
        "local_meta": local_res
    }

