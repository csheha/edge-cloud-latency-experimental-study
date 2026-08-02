<div align="center">

# ☁️ Cloud vs. Edge Latency on Kubernetes

**Measuring real-world latency and performance differences between cloud and edge workloads using a two-VM KubeEdge deployment.**

![KubeEdge](https://img.shields.io/badge/KubeEdge-v1.17.0-blue?logo=kubernetes)
![Istio](https://img.shields.io/badge/Istio-1.20-purple?logo=istio)
![k6](https://img.shields.io/badge/load%20testing-k6-7D64FF?logo=k6)
![License](https://img.shields.io/badge/license-MIT-green)

*SE 8101 Research Project · D.G. Chanudi Shehani (20APSE4833)*
*Sabaragamuwa University of Sri Lanka, Faculty of Computing*

</div>

---

## 📌 What is this project?

Most edge-computing benchmarks fake the "edge" by running everything on a single machine and injecting software delays. This project replaces that with a **real two-VM setup** where cloud and edge are physically separate nodes communicating over an actual LAN.

Three types of latency are measured across **12 network scenarios** (4 delay levels × 3 packet-loss rates):

| Latency Type | Path |
|---|---|
| **End-to-end (E2E)** | Client → Service |
| **Pod-to-pod (P2P)** | Cloud pod ↔ Edge pod (ICMP ping) |
| **Ingress** | Client → Istio IngressGateway → Service |

---

## 🏗️ Architecture

![Architecture diagram — VM1 (cloud node) and VM2 (edge node) connected over a real LAN via the KubeEdge CloudCore–EdgeCore tunnel](docs/architecture.png)

| Node | Role | Key components |
|---|---|---|
| **VM1** | Cloud node | Minikube · Kubernetes control plane · KubeEdge CloudCore · Istio IngressGateway · Prometheus · Grafana · k6 |
| **VM2** | Edge node | KubeEdge EdgeCore · edge-echo app · netem sidecar |

The two VMs talk over a real LAN — measured latency is actual round-trip time, not simulated. `tc netem` is layered on top to inject controlled delay and packet loss for each scenario.

> **Notable design choices**
> - Each pod carries a privileged `netem-sidecar` container that handles `tc qdisc` commands without touching the app container.
> - Istio sidecar injection is enabled **only** on `cloud-tier` — KubeEdge edge nodes don't reliably support Envoy sidecars.
> - KubeEdge edge nodes have no `kube-proxy`, so NodePort services don't work there. A `socat` forwarder on the VM2 host bridges traffic instead.

---

## 🗂️ Repository Structure

```
.
├── experiments/              # Load test script + 6 experiment runners
│   ├── load_test.js          # Shared k6 script (10 VUs, 30 s, NDJSON output)
│   ├── run_cloud_e2e.sh      # Cloud end-to-end   (12 scenarios, ~15 min)
│   ├── run_cloud_p2p.sh      # Cloud pod-to-pod   (12 scenarios, ~8 min)
│   ├── run_cloud_ingress.sh  # Cloud ingress       (12 scenarios, ~15 min)
│   ├── run_edge_e2e.sh       # Edge end-to-end    (12 scenarios, ~15 min)
│   ├── run_edge_p2p.sh       # Edge pod-to-pod    (12 scenarios, ~8 min)
│   └── run_edge_ingress.sh   # Edge ingress        (12 scenarios, ~15 min)
│
├── kubeedge/
│   ├── cloud-tier/           # Deployment + Service + Istio Gateway for VM1
│   └── edge-tier/            # Deployment + Service + Istio Gateway for VM2
│
├── kubernetes/
│   └── namespaces.yaml       # Creates cloud-tier and edge-tier namespaces
│
├── Results_Analysis/
│   ├── analysis/
│   │   ├── extract_all_results.py  # Raw results → results_summary.csv
│   │   ├── run_all_graphs.py       # Generates all figures in one command
│   │   ├── graphs/                 # One Python script per figure (fig1–fig10)
│   │   └── figures/                # Output PNGs/PDFs (auto-generated)
│   └── results_*/                  # Raw k6 JSON and ping .txt files
│
├── docs/                     # Architecture diagram + setup guides
├── APPENDIX.md               # Full code listings for the thesis appendix
└── CITATION.cff              # Citation metadata
```

---

## ⚙️ Prerequisites

- 2 × Ubuntu 22.04 VMs on the **same LAN** (bridged networking, not NAT), able to ping each other
- **VM1:** Docker · kubectl · Minikube · keadm (KubeEdge v1.17.0) · Istio 1.20 · Helm · k6
- **VM2:** Docker · keadm (KubeEdge v1.17.0)
- Prometheus + Grafana via the `kube-prometheus-stack` Helm chart (on VM1)
- Passwordless SSH from VM1 → VM2 (the experiment scripts use `ssh chanudi@<VM2_IP>`)

---

## 🚀 Setup

**1. Bootstrap the cluster (VM1)**
```bash
keadm init
# note the join token printed at the end
```

**2. Join the edge node (VM2)**
```bash
keadm join --cloudcore-ipport=<VM1_IP>:10000 --token=<TOKEN>
```

**3. Create namespaces and label nodes (VM1)**
```bash
kubectl apply -f kubernetes/namespaces.yaml
kubectl label node minikube            tier=cloud
kubectl label node <edge-node-name>    tier=edge
```

**4. Deploy the workloads**
```bash
kubectl apply -f kubeedge/cloud-tier/
kubectl apply -f kubeedge/edge-tier/
```

**5.** Install Istio (minimal profile, pinned to VM1) and enable sidecar injection on `cloud-tier`.

**6.** Install Prometheus, Grafana, and k6 on VM1.

> Full step-by-step commands, expected outputs, and troubleshooting tips are in [`docs/`](docs/).

---

## 🧪 Running the Experiments

Run all six scripts from VM1 in the order below. Each one sweeps 12 scenarios automatically.

```bash
chmod +x experiments/*.sh

./experiments/run_edge_e2e.sh       # ~15 min
./experiments/run_edge_p2p.sh       # ~ 8 min
./experiments/run_edge_ingress.sh   # ~15 min
./experiments/run_cloud_e2e.sh      # ~15 min
./experiments/run_cloud_p2p.sh      # ~ 8 min
./experiments/run_cloud_ingress.sh  # ~15 min
```

Each script injects delay/loss with `tc netem`, runs k6 (or ping), saves results, and resets the network. When done, verify each `results_*/` folder contains exactly **12 files** before moving to analysis.

### The 12 scenarios

| # | Injected Delay | Packet Loss |   | # | Injected Delay | Packet Loss |
|---|---------------|-------------|---|---|---------------|-------------|
| 1 | 10 ms | 0% | | 7  | 100 ms | 0%  |
| 2 | 10 ms | 5% | | 8  | 100 ms | 5%  |
| 3 | 10 ms | 10% | | 9  | 100 ms | 10% |
| 4 | 50 ms | 0% | | 10 | 200 ms | 0%  |
| 5 | 50 ms | 5% | | 11 | 200 ms | 5%  |
| 6 | 50 ms | 10% | | 12 | 200 ms | 10% |

---

## 📊 Results & Analysis

### 1. Install Python dependencies
```bash
pip install matplotlib numpy pandas scipy seaborn
```

### 2. Extract and aggregate results
```bash
mkdir -p Results_Analysis/analysis/figures
python3 Results_Analysis/analysis/extract_all_results.py
# → writes Results_Analysis/analysis/results_summary.csv
```

### 3. Generate all figures
```bash
python3 Results_Analysis/analysis/run_all_graphs.py
# → saves PNGs/PDFs to Results_Analysis/analysis/figures/
```

### Generated figures

| Figure | Description |
|--------|-------------|
| `fig1_e2e_bar` | E2E latency (p95) grouped bar chart across all 12 scenarios |
| `fig2_p2p_line` | P2P latency vs. injected delay — cloud vs. edge |
| `fig3_ingress_overhead` | Ingress overhead comparison |
| `fig4_packet_loss` | Effect of packet loss on E2E latency |
| `fig5_boxplot` | Latency distribution box plots |
| `fig6_cdf` | Cumulative distribution function of E2E latency |
| `fig7_heatmap` | Latency heatmap (delay × loss) |
| `fig8_throughput` | Throughput (req/s) comparison |
| `fig10_p2p_validation` | Injected vs. measured P2P delay scatter plot |

---

## 🔑 Key Findings & Notes

- **Real RTT matters.** Pod-to-pod latency between tiers reflects actual VM-to-VM round-trip time, not the ~0 ms seen in single-node simulations — this is the core improvement over earlier Minikube-only baselines.
- **Additive delay.** `tc netem` delay stacks on top of the real network RTT, producing more realistic total latency figures than pure simulation.
- **Tunnel overhead.** The KubeEdge CloudCore–EdgeCore WebSocket tunnel adds small but measurable overhead to `kubectl exec` calls against edge pods.
- **High loss caution.** At 10%+ packet loss the KubeEdge tunnel keepalive can be disrupted — watch for node `NotReady` events during high-loss scenarios.

---

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| KubeEdge v1.17.0 | Cloud–edge Kubernetes orchestration |
| Kubernetes (Minikube) | Cloud-node cluster |
| Istio 1.20 | Ingress gateway + service mesh |
| k6 | HTTP load testing |
| Prometheus + Grafana | Metrics collection and dashboards |
| tc netem | Network delay and packet-loss injection |
| Docker | Container runtime |
| Helm | Kubernetes package management |
| Python (NumPy, pandas, matplotlib) | Results analysis and visualisation |

---

## 📄 Citation

If you use this work, please cite it using the metadata in [`CITATION.cff`](CITATION.cff).
