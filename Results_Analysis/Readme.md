# Latency & Performance Evaluation of Cloud vs. Edge Kubernetes Deployments

## Overview

This repository contains the experimental data, analysis scripts, and generated figures for a comparative performance study of microservice deployments on cloud and edge Kubernetes clusters. The study systematically evaluates end-to-end (E2E) HTTP latency, Kubernetes Ingress overhead, peer-to-peer (P2P) network latency, and throughput under varying simulated network conditions.

Experiments are conducted across 12 scenarios defined by combinations of injected one-way delay (10, 50, 100, 200 ms) and packet loss rate (0%, 5%, 10%), enabling controlled analysis of how network degradation affects each deployment environment.

---

## Repository Structure

```
.
├── results_cloud_e2e/          # k6 JSON output — cloud deployment, E2E latency tests
├── results_edge_e2e/           # k6 JSON output — edge deployment, E2E latency tests
├── results_cloud_ingress/      # k6 JSON output — cloud deployment, Ingress overhead tests
├── results_edge_ingress/       # k6 JSON output — edge deployment, Ingress overhead tests
├── results_cloud_p2p/          # ICMP ping results — cloud inter-pod latency
├── results_edge_p2p/           # ICMP ping results — edge inter-pod latency
└── analysis/
    ├── extract_all_results.py  # Parses raw results and generates results_summary.csv
    ├── results_summary.csv     # Aggregated statistics (auto-generated)
    ├── run_all_graphs.py       # Runs all figure scripts in sequence
    ├── graphs/                 # Individual Python scripts, one per figure
    └── figures/                # Output figures (PNG/PDF, auto-generated)
```

---

## Experimental Scenarios

Each of the 12 scenarios applies a specific combination of simulated network impairment:

| Scenario | Injected Delay | Packet Loss |
|----------|---------------|-------------|
| 1        | 10 ms         | 0%          |
| 2        | 10 ms         | 5%          |
| 3        | 10 ms         | 10%         |
| 4        | 50 ms         | 0%          |
| 5        | 50 ms         | 5%          |
| 6        | 50 ms         | 10%         |
| 7        | 100 ms        | 0%          |
| 8        | 100 ms        | 5%          |
| 9        | 100 ms        | 10%         |
| 10       | 200 ms        | 0%          |
| 11       | 200 ms        | 5%          |
| 12       | 200 ms        | 10%         |

Load testing is performed using [k6](https://k6.io/), with E2E and Ingress results stored as NDJSON (newline-delimited JSON). P2P measurements are collected via ICMP ping (20 packets per scenario).

---

## Dependencies

Install required Python packages before running any scripts:

```bash
pip install matplotlib numpy pandas scipy seaborn
```

Python 3.8 or later is recommended.

---

## Reproducing the Analysis

Execute the following steps in order from the repository root:

**Step 1 — Create output directories**
```bash
mkdir -p analysis/figures
```

**Step 2 — Extract and aggregate raw results**
```bash
python3 analysis/extract_all_results.py
```
This parses all raw result files and writes the aggregated statistics to `analysis/results_summary.csv`. Verify the output before proceeding.

**Step 3 — (Optional) Verify aggregated data**
```bash
cat analysis/results_summary.csv
```

**Step 4 — (Optional) Test a single figure**
```bash
python3 analysis/graphs/fig1_e2e_bar.py
```

**Step 5 — Generate all figures**
```bash
python3 analysis/run_all_graphs.py
```
All figures are saved to `analysis/figures/`.

---

## Generated Figures

| File | Description |
|------|-------------|
| `fig1_e2e_bar.pdf/png` | Grouped bar chart of E2E latency (p95) across all scenarios |
| `fig2_p2p_line.png`    | P2P latency vs. injected delay for cloud and edge |
| `fig3_ingress_overhead.png` | Ingress latency overhead comparison (cloud vs. edge) |
| `fig4_packet_loss.png` | Effect of packet loss on E2E latency (line chart) |
| `fig5_boxplot.png`     | Box plot of latency distributions per scenario |
| `fig6_cdf.png`         | Cumulative distribution function of E2E latency |
| `fig7_heatmap.png`     | Latency heatmap across delay and loss dimensions |
| `fig8_throughput.png`  | Throughput (requests/sec) comparison |
| `fig10_p2p_validation.png` | Scatter plot validating injected vs. measured P2P delay |

---

## Data Format

**E2E and Ingress results** (`*.json`) are NDJSON files produced by k6. Each line is either a `Metric` definition or a `Point` record. The primary metric of interest is `http_req_duration` (milliseconds). Additional metrics include `http_reqs`, `http_req_failed`, `error_rate`, and `response_time`.

**P2P results** (`*.txt`) are standard Linux `ping` outputs. The `extract_all_results.py` script parses the `rtt min/avg/max/mdev` summary line from each file.
