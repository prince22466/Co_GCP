"""
Web Source Connector
Fetches live data from Web APIs / Websites, tracking latency, response status, and payload volume.
"""

import time
import requests
import pandas as pd
from datetime import datetime

DEFAULT_WEB_ENDPOINTS = {
    "Weather Telemetry (Open-Meteo)": "https://api.open-meteo.com/v1/forecast?latitude=40.71&longitude=-74.01&hourly=temperature_2m,relative_humidity_2m",
    "Crypto Rates (CoinGecko)": "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,solana&vs_currencies=usd,eur",
}

def fetch_web_data(endpoint_url=None, timeout=6):
    if not endpoint_url:
        endpoint_url = DEFAULT_WEB_ENDPOINTS["Weather Telemetry (Open-Meteo)"]
        
    start_time = time.time()
    try:
        resp = requests.get(
            endpoint_url,
            headers={"User-Agent": "DataPlatform-DistributedEngine/1.0"},
            timeout=timeout
        )
        latency_ms = round((time.time() - start_time) * 1000, 1)
        status_code = resp.status_code
        payload_bytes = len(resp.content)
        payload_kb = round(payload_bytes / 1024, 2)
        
        records = []
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if status_code == 200:
            json_data = resp.json()
            # If open-meteo hourly data
            if "hourly" in json_data and "time" in json_data["hourly"]:
                times = json_data["hourly"]["time"][:24] # last 24 intervals
                temps = json_data["hourly"].get("temperature_2m", [])[:24]
                humidities = json_data["hourly"].get("relative_humidity_2m", [])[:24]
                for i in range(len(times)):
                    records.append({
                        "record_id": f"WEB-METEO-{i:03d}",
                        "timestamp": times[i].replace("T", " "),
                        "source": "Web API (Open-Meteo)",
                        "source_code": "web",
                        "source_badge": "badge-green",
                        "category": "IoT Sensor Telemetry",
                        "entity_name": f"NYC-Meteo-Station-{i:02d}",
                        "value": float(temps[i]) if i < len(temps) else 20.0,
                        "metric_unit": "degC",
                        "latency_ms": round(latency_ms / 24, 2),
                        "status": "Live Synced"
                    })
            else:
                # Generic JSON parsed records
                records.append({
                    "record_id": "WEB-GEN-001",
                    "timestamp": now_str,
                    "source": "Web API (Custom)",
                    "source_code": "web",
                    "source_badge": "badge-green",
                    "category": "Customer Clickstream",
                    "entity_name": "Web-JSON-Payload",
                    "value": float(payload_kb),
                    "metric_unit": "KB",
                    "latency_ms": latency_ms,
                    "status": "Live Synced"
                })
        else:
            records.append({
                "record_id": "WEB-ERR-001",
                "timestamp": now_str,
                "source": "Web API (Degraded)",
                "source_code": "web",
                "source_badge": "badge-amber",
                "category": "Auth & Audit Events",
                "entity_name": f"HTTP-{status_code}",
                "value": 0.0,
                "metric_unit": "count",
                "latency_ms": latency_ms,
                "status": "Degraded"
            })
            
        df = pd.DataFrame(records)
        return {
            "status": "Healthy" if status_code == 200 else "Degraded",
            "status_code": status_code,
            "latency_ms": latency_ms,
            "payload_kb": payload_kb,
            "records_count": len(records),
            "df": df,
            "error": None
        }
    except Exception as e:
        latency_ms = round((time.time() - start_time) * 1000, 1)
        fallback_records = [{
            "record_id": "WEB-CACHE-001",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source": "Web API (Cached)",
            "source_code": "web",
            "source_badge": "badge-amber",
            "category": "Customer Clickstream",
            "entity_name": "Web-Offline-Fallback",
            "value": 42.0,
            "metric_unit": "hits",
            "latency_ms": latency_ms,
            "status": "Offline Cached"
        }]
        return {
            "status": "Offline / Cache",
            "status_code": 0,
            "latency_ms": latency_ms,
            "payload_kb": 1.2,
            "records_count": 1,
            "df": pd.DataFrame(fallback_records),
            "error": str(e)
        }

