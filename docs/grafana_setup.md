# Grafana Setup and Dashboard Guide

How to access Grafana, configure dashboards for the research, and export panels.

## Access Grafana

```bash
# Port-forward Grafana to localhost (run on VM1)
kubectl port-forward svc/monitoring-grafana 3000:80 -n monitoring &

# Open in browser
echo "http://localhost:3000"
# Username: admin
# Password: prom-operator
```

---

## Add VM2 (Edge Node) as Prometheus Scrape Target

Prometheus cannot auto-scrape VM2 because it is a KubeEdge edge node, not a
standard Kubernetes node. Install node_exporter on VM2 manually:

```bash
# On VM2 — install node_exporter
wget https://github.com/prometheus/node_exporter/releases/download/v1.7.0/node_exporter-1.7.0.linux-amd64.tar.gz
tar xzf node_exporter-1.7.0.linux-amd64.tar.gz
sudo cp node_exporter-1.7.0.linux-amd64/node_exporter /usr/local/bin/

sudo tee /etc/systemd/system/node_exporter.service << 'EOF'
[Unit]
Description=Node Exporter
After=network.target

[Service]
ExecStart=/usr/local/bin/node_exporter
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable node_exporter
sudo systemctl start node_exporter

# Verify
curl http://localhost:9100/metrics | head -5
```

Add VM2 as a static scrape target in Prometheus:

```bash
# On VM1 — patch Prometheus to scrape VM2 node_exporter
kubectl apply -f - << 'EOF'
apiVersion: monitoring.coreos.com/v1alpha1
kind: ScrapeConfig
metadata:
  name: edge-node-vm2
  namespace: monitoring
  labels:
    prometheus: monitoring-kube-prometheus
spec:
  staticConfigs:
    - targets:
        - "192.168.1.144:9100"
      labels:
        node: edge-node-vm2
        role: edge
EOF
```

---

## Key PromQL Queries

### CPU Utilisation

```promql
# Cloud pod CPU (rate over 1m)
rate(container_cpu_usage_seconds_total{
  namespace="cloud-tier",
  container="cloud-echo"
}[1m]) * 1000

# Edge node CPU (from node_exporter on VM2)
100 - (avg(rate(node_cpu_seconds_total{
  job="edge-node-vm2",
  mode="idle"
}[1m])) * 100)
```

### Memory Usage

```promql
# Cloud pod memory working set (MiB)
container_memory_working_set_bytes{
  namespace="cloud-tier",
  container="cloud-echo"
} / (1024 * 1024)

# Edge node memory available (MiB)
node_memory_MemAvailable_bytes{job="edge-node-vm2"} / (1024 * 1024)
```

### Network Bandwidth

```promql
# Cloud pod receive bandwidth (KB/s)
rate(container_network_receive_bytes_total{
  namespace="cloud-tier",
  pod=~"cloud-echo.*"
}[1m]) / 1024

# Cloud pod transmit bandwidth (KB/s)
rate(container_network_transmit_bytes_total{
  namespace="cloud-tier",
  pod=~"cloud-echo.*"
}[1m]) / 1024

# Edge node receive (from node_exporter on VM2)
rate(node_network_receive_bytes_total{
  job="edge-node-vm2",
  device="enp0s3"
}[1m]) / 1024
```

---

## Recommended Grafana Panels

### Panel G1 — Cloud Node CPU

- Type: Time series
- Query: `rate(container_cpu_usage_seconds_total{namespace="cloud-tier", container="cloud-echo"}[1m]) * 1000`
- Unit: Millicores
- Y-axis max: 1100 (slightly above 1000m limit)
- Add threshold line at 1000m (CPU limit)

### Panel G2 — Edge Node CPU

- Type: Time series
- Query: `100 - (avg(rate(node_cpu_seconds_total{job="edge-node-vm2", mode="idle"}[1m])) * 100)`
- Unit: Percent
- Y-axis max: 100

### Panel G3 — Cloud Pod Memory

- Type: Time series
- Query: `container_memory_working_set_bytes{namespace="cloud-tier", container="cloud-echo"} / (1024*1024)`
- Unit: MiB
- Add threshold at 512 (memory limit)

### Panel G4 — Edge Node Memory

- Type: Time series
- Query: `node_memory_MemAvailable_bytes{job="edge-node-vm2"} / (1024*1024)`
- Unit: MiB available

### Panel G5 — Cloud Network I/O

- Type: Time series
- Query A (Receive): `rate(container_network_receive_bytes_total{namespace="cloud-tier", pod=~"cloud-echo.*"}[1m]) / 1024`
- Query B (Transmit): `rate(container_network_transmit_bytes_total{namespace="cloud-tier", pod=~"cloud-echo.*"}[1m]) / 1024`
- Unit: KB/s

### Panel G6 — Edge Network I/O

- Type: Time series
- Query A: `rate(node_network_receive_bytes_total{job="edge-node-vm2", device="enp0s3"}[1m]) / 1024`
- Query B: `rate(node_network_transmit_bytes_total{job="edge-node-vm2", device="enp0s3"}[1m]) / 1024`
- Unit: KB/s

---

## Exporting Prometheus Data to CSV

Run this script after each experiment session to export time-series data
for the duration of the experiment:

```python
#!/usr/bin/env python3
# analysis/export_prometheus.py
"""
Exports Prometheus metrics to CSV for the duration of a given experiment window.
Usage: python3 export_prometheus.py --start "2025-08-01 10:00:00" --end "2025-08-01 10:32:00"
"""
import requests
import pandas as pd
import argparse
from datetime import datetime

PROMETHEUS_URL = "http://localhost:9090"   # adjust if different

QUERIES = {
    "cloud_cpu_millicores": (
        'rate(container_cpu_usage_seconds_total{namespace="cloud-tier",'
        'container="cloud-echo"}[1m]) * 1000'
    ),
    "cloud_memory_mib": (
        'container_memory_working_set_bytes{namespace="cloud-tier",'
        'container="cloud-echo"} / (1024*1024)'
    ),
    "cloud_net_rx_kbps": (
        'rate(container_network_receive_bytes_total{namespace="cloud-tier",'
        'pod=~"cloud-echo.*"}[1m]) / 1024'
    ),
    "cloud_net_tx_kbps": (
        'rate(container_network_transmit_bytes_total{namespace="cloud-tier",'
        'pod=~"cloud-echo.*"}[1m]) / 1024'
    ),
    "edge_node_cpu_pct": (
        '100 - (avg(rate(node_cpu_seconds_total{job="edge-node-vm2",'
        'mode="idle"}[1m])) * 100)'
    ),
    "edge_net_rx_kbps": (
        'rate(node_network_receive_bytes_total{job="edge-node-vm2",'
        'device="enp0s3"}[1m]) / 1024'
    ),
}

def fetch_range(query, start, end, step="15s"):
    r = requests.get(f"{PROMETHEUS_URL}/api/v1/query_range", params={
        "query": query,
        "start": start.isoformat() + "Z",
        "end": end.isoformat() + "Z",
        "step": step,
    })
    data = r.json().get("data", {}).get("result", [])
    rows = []
    for series in data:
        for ts, val in series["values"]:
            rows.append({"timestamp": ts, "value": float(val)})
    return pd.DataFrame(rows)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True)
    parser.add_argument("--end",   required=True)
    args = parser.parse_args()

    start = datetime.strptime(args.start, "%Y-%m-%d %H:%M:%S")
    end   = datetime.strptime(args.end,   "%Y-%m-%d %H:%M:%S")

    all_data = {}
    for name, query in QUERIES.items():
        df = fetch_range(query, start, end)
        df = df.rename(columns={"value": name}).set_index("timestamp")
        all_data[name] = df

    combined = pd.concat(all_data.values(), axis=1)
    combined.index = pd.to_datetime(combined.index, unit='s')
    out = f"analysis/prometheus_{start.strftime('%Y%m%d_%H%M')}.csv"
    combined.to_csv(out)
    print(f"Saved: {out}")
```

---

## Viewing Grafana During Experiments

To monitor resource usage in real time while experiments run:

```bash
# Keep port-forward running in background
kubectl port-forward svc/monitoring-grafana 3000:80 -n monitoring &

# Open Grafana at http://localhost:3000
# Navigate to: Dashboards → Browse → Kubernetes → Compute Resources → Pod

# Filter by:
# Namespace: cloud-tier or edge-tier
# Pod: cloud-echo-* or edge-echo-*
```

Export screenshots of the CPU, memory, and network panels during each experiment
run for inclusion in the thesis as Figures 4.6a, 4.6b, 4.7a, 4.7b, 4.8a, 4.8b.
