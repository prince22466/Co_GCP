"""
Local Laptop Source Connector
Reads files from the local filesystem or uploaded datasets (CSV, JSON, Parquet).
"""

import os
import time
import pandas as pd
from datetime import datetime

DEFAULT_LOCAL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data",
    "local_laptop_data.csv"
)

def fetch_local_data(file_obj_or_path=None):
    start_time = time.time()
    path_used = file_obj_or_path or DEFAULT_LOCAL_PATH
    
    try:
        if hasattr(file_obj_or_path, "read"):
            # Streamlit UploadedFile object
            df_raw = pd.read_csv(file_obj_or_path)
            file_name = getattr(file_obj_or_path, "name", "Uploaded-File.csv")
            file_size_kb = round(file_obj_or_path.size / 1024, 2) if hasattr(file_obj_or_path, "size") else 12.0
        else:
            if not os.path.exists(path_used):
                raise FileNotFoundError(f"Local file not found: {path_used}")
            df_raw = pd.read_csv(path_used)
            file_name = os.path.basename(path_used)
            file_size_kb = round(os.path.getsize(path_used) / 1024, 2)
            
        latency_ms = round((time.time() - start_time) * 1000, 2)
        
        # Standardize columns to unified schema
        records = []
        for idx, row in df_raw.iterrows():
            rec_id = str(row.get("record_id", f"LOC-{idx:04d}"))
            ts = str(row.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            cat = str(row.get("category", "Financial Transactions"))
            entity = str(row.get("entity_name", f"Local-Node-{idx:02d}"))
            val = float(row.get("amount_usd", row.get("value", 100.0)))
            proc_ms = float(row.get("processing_time_ms", latency_ms))
            st = str(row.get("status", "Synced"))
            
            records.append({
                "record_id": rec_id,
                "timestamp": ts,
                "source": "Local Laptop (File IO)",
                "source_code": "local",
                "source_badge": "badge-amber",
                "category": cat,
                "entity_name": entity,
                "value": val,
                "metric_unit": "USD" if "USD" in str(row.keys()) or "amount" in str(row.keys()).lower() else "units",
                "latency_ms": proc_ms,
                "status": st
            })
            
        df = pd.DataFrame(records)
        return {
            "status": "Healthy (Local NVMe)",
            "file_name": file_name,
            "latency_ms": latency_ms,
            "payload_kb": file_size_kb,
            "records_count": len(records),
            "df": df,
            "error": None
        }
    except Exception as e:
        latency_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "status": "Read Error",
            "file_name": "Error",
            "latency_ms": latency_ms,
            "payload_kb": 0.0,
            "records_count": 0,
            "df": pd.DataFrame(),
            "error": str(e)
        }

