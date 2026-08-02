# Figure Generation

Python scripts to generate all research figures from `results_summary.csv`.

## Prerequisites

```bash
pip3 install matplotlib seaborn pandas numpy scipy --break-system-packages
```

---

## CSV Structure

`analysis/results_summary.csv` contains these columns:

| Column | Description |
|--------|-------------|
| `scenario` | 1–12 |
| `delay_ms` | 10, 50, 100, 200 |
| `loss_pct` | 0, 5, 10 |
| `label` | e.g. `50ms/5%` |
| `edge_e2e_p50/p95/p99` | Edge E2E percentiles (ms) |
| `edge_e2e_mean/std/min/max` | Edge E2E descriptive stats |
| `cloud_e2e_p50/p95/p95/p99` | Cloud E2E percentiles (ms) |
| `cloud_e2e_mean/std/min/max` | Cloud E2E descriptive stats |
| `edge_ing_p95/mean` | Edge Ingress p95 and mean |
| `cloud_ing_p95/mean` | Cloud Ingress p95 and mean |
| `edge_p2p_avg/min` | Edge P2P ping avg and min (ms) |
| `cloud_p2p_avg/min` | Cloud P2P ping avg and min (ms) |
| `edge_throughput` | Edge requests/sec |
| `cloud_throughput` | Cloud requests/sec |

---

## Figure 1 — P95 E2E Latency Bar Chart

```python
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

df = pd.read_csv('analysis/results_summary.csv')

x = np.arange(len(df))
width = 0.35

fig, ax = plt.subplots(figsize=(14, 6))
bars1 = ax.bar(x - width/2, df['edge_e2e_p95'], width,
               label='Edge (VM2)', color='#2E75B6', alpha=0.85)
bars2 = ax.bar(x + width/2, df['cloud_e2e_p95'], width,
               label='Cloud (VM1)', color='#ED7D31', alpha=0.85)

ax.set_xlabel('Network Scenario', fontsize=12)
ax.set_ylabel('P95 Latency (ms)', fontsize=12)
ax.set_title('P95 End-to-End Latency: Edge vs Cloud (All 12 Scenarios)', fontsize=13)
ax.set_xticks(x)
ax.set_xticklabels(df['label'], rotation=30, ha='right')
ax.legend(fontsize=11)
ax.grid(axis='y', alpha=0.3)

for bar in bars1:
    ax.annotate(f'{bar.get_height():.0f}',
                xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                xytext=(0, 3), textcoords='offset points',
                ha='center', va='bottom', fontsize=7.5)
for bar in bars2:
    ax.annotate(f'{bar.get_height():.0f}',
                xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                xytext=(0, 3), textcoords='offset points',
                ha='center', va='bottom', fontsize=7.5)

plt.tight_layout()
plt.savefig('analysis/fig1_e2e_p95_bar.png', dpi=150)
plt.show()
```

---

## Figure 2 — P2P Latency vs Injected Delay

```python
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

df = pd.read_csv('analysis/results_summary.csv')

# Split by loss level
df0  = df[df['loss_pct'] == 0]
df5  = df[df['loss_pct'] == 5]
df10 = df[df['loss_pct'] == 10]

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

for ax, dfl, title in [
    (axes[0], df0,  '0% Packet Loss'),
    (axes[1], df5,  '5% Packet Loss'),
]:
    ax.plot(dfl['delay_ms'], dfl['edge_p2p_avg'],
            'o-', color='#2E75B6', label='Edge P2P (VM2→VM1)', linewidth=2)
    ax.plot(dfl['delay_ms'], dfl['cloud_p2p_avg'],
            's--', color='#ED7D31', label='Cloud P2P (VM1→VM2)', linewidth=2)
    # Ideal y=x line
    max_d = max(dfl['delay_ms'])
    ax.plot([0, max_d], [0, max_d], 'k--', alpha=0.3, label='y = x (ideal)')
    ax.set_xlabel('Injected Delay (ms)', fontsize=11)
    ax.set_ylabel('Measured RTT (ms)', fontsize=11)
    ax.set_title(f'P2P RTT vs Injected Delay — {title}', fontsize=12)
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig('analysis/fig2_p2p_latency.png', dpi=150)
plt.show()
```

---

## Figure 4 — Effect of Packet Loss on Latency

```python
import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv('analysis/results_summary.csv')
delays = [10, 50, 100, 200]
colours = ['#1A5C38', '#2E75B6', '#7B3800', '#7B0000']

fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=False)

for ax, arch, col_prefix, title in [
    (axes[0], 'Edge', 'edge_e2e_p95', 'Edge (VM2)'),
    (axes[1], 'Cloud', 'cloud_e2e_p95', 'Cloud (VM1)'),
]:
    for delay, colour in zip(delays, colours):
        sub = df[df['delay_ms'] == delay].sort_values('loss_pct')
        ax.plot(sub['loss_pct'], sub[col_prefix],
                'o-', color=colour, linewidth=2, label=f'{delay}ms delay')
    ax.set_xlabel('Packet Loss (%)', fontsize=11)
    ax.set_ylabel('P95 Latency (ms)', fontsize=11)
    ax.set_title(f'Effect of Packet Loss — {title}', fontsize=12)
    ax.set_xticks([0, 5, 10])
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig('analysis/fig4_packet_loss_effect.png', dpi=150)
plt.show()
```

---

## Figure 5 — Latency Distribution Scatter Plot

```python
# This figure requires the raw per-request JSON files, not the summary CSV.
# Run analysis/extract_raw_points.py first to generate raw_latencies.csv

import pandas as pd
import matplotlib.pyplot as plt

raw = pd.read_csv('analysis/raw_latencies.csv')
# Columns: scenario, label, arch (edge/cloud), latency_ms

fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharey=True)

for ax, arch in [(axes[0], 'edge'), (axes[1], 'cloud')]:
    sub = raw[raw['arch'] == arch]
    scenarios = sub['scenario'].unique()
    medians = sub.groupby('scenario')['latency_ms'].median()
    ax.scatter(sub['scenario'], sub['latency_ms'],
               alpha=0.05, s=1, color='#2E75B6' if arch=='edge' else '#ED7D31')
    ax.scatter(scenarios, medians, color='black', s=20, zorder=5, label='Median')
    ax.set_xlabel('Scenario', fontsize=11)
    ax.set_ylabel('Latency (ms)', fontsize=11)
    ax.set_title(f'Latency Distribution — {"Edge (VM2)" if arch=="edge" else "Cloud (VM1)"}',
                 fontsize=12)
    ax.set_xticks(range(1, 13))

plt.tight_layout()
plt.savefig('analysis/fig5_latency_distribution.png', dpi=150)
plt.show()
```

---

## Figure 6 — CDF at Baseline (10ms/0% loss)

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Requires raw_latencies.csv
raw = pd.read_csv('analysis/raw_latencies.csv')
baseline = raw[raw['scenario'] == 1]

fig, ax = plt.subplots(figsize=(9, 5))

for arch, colour, label in [
    ('edge',  '#2E75B6', 'Edge (VM2)'),
    ('cloud', '#ED7D31', 'Cloud (VM1)'),
]:
    vals = baseline[baseline['arch'] == arch]['latency_ms'].sort_values()
    cdf  = np.arange(1, len(vals)+1) / len(vals)
    ax.plot(vals, cdf, color=colour, linewidth=2.5, label=label)

ax.axvline(100, color='gray', linestyle='--', alpha=0.7, label='100ms SLA')
ax.axvline(200, color='black', linestyle='--', alpha=0.7, label='200ms SLA')
ax.axhline(0.95, color='red', linestyle=':', alpha=0.6, label='p95 reference')
ax.set_xlabel('Latency (ms)', fontsize=12)
ax.set_ylabel('Cumulative Probability', fontsize=12)
ax.set_title('CDF of E2E Latency — Baseline (10ms delay, 0% loss)', fontsize=13)
ax.legend(fontsize=11)
ax.set_xlim(0, 250)
ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig('analysis/fig6_cdf_baseline.png', dpi=150)
plt.show()
```

---

## Figure 7 — P95 Latency Heatmap (4×3 Matrix)

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

df = pd.read_csv('analysis/results_summary.csv')

delays = [10, 50, 100, 200]
losses = [0, 5, 10]

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

for ax, col, title in [
    (axes[0], 'edge_e2e_p95',  'Edge (VM2)'),
    (axes[1], 'cloud_e2e_p95', 'Cloud (VM1)'),
]:
    matrix = np.zeros((len(delays), len(losses)))
    annot  = np.empty_like(matrix, dtype=object)
    for i, d in enumerate(delays):
        for j, l in enumerate(losses):
            val = df[(df['delay_ms']==d) & (df['loss_pct']==l)][col].values
            matrix[i, j] = val[0] if len(val) else np.nan
            annot[i, j]  = f'{val[0]:.0f}' if len(val) else 'N/A'

    sns.heatmap(matrix, annot=annot, fmt='', ax=ax,
                xticklabels=[f'{l}%' for l in losses],
                yticklabels=[f'{d}ms' for d in delays],
                cmap='YlOrRd', linewidths=0.5,
                cbar_kws={'label': 'P95 Latency (ms)'})
    ax.set_xlabel('Packet Loss (%)', fontsize=11)
    ax.set_ylabel('Injected Delay (ms)', fontsize=11)
    ax.set_title(f'P95 E2E Latency Heatmap — {title}', fontsize=12)

plt.tight_layout()
plt.savefig('analysis/fig7_heatmap.png', dpi=150)
plt.show()
```

---

## Figure 8 — Throughput Bar Chart

```python
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

df = pd.read_csv('analysis/results_summary.csv')

x = np.arange(len(df))
width = 0.35

fig, ax = plt.subplots(figsize=(14, 5))
ax.bar(x - width/2, df['edge_throughput'],  width,
       label='Edge (VM2)', color='#2E75B6', alpha=0.85)
ax.bar(x + width/2, df['cloud_throughput'], width,
       label='Cloud (VM1)', color='#ED7D31', alpha=0.85)

ax.set_xlabel('Network Scenario', fontsize=12)
ax.set_ylabel('Throughput (requests/sec)', fontsize=12)
ax.set_title('HTTP Throughput: Edge vs Cloud (10 VUs, 30s)', fontsize=13)
ax.set_xticks(x)
ax.set_xticklabels(df['label'], rotation=30, ha='right')
ax.legend(fontsize=11)
ax.grid(axis='y', alpha=0.3)

plt.tight_layout()
plt.savefig('analysis/fig8_throughput.png', dpi=150)
plt.show()
```

---

## Figure 10 — Validation Scatter (Injected vs Measured P2P)

```python
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

df = pd.read_csv('analysis/results_summary.csv')

fig, ax = plt.subplots(figsize=(7, 6))

ax.scatter(df['delay_ms'], df['edge_p2p_avg'],
           color='#2E75B6', s=60, label='Edge P2P (VM2→VM1)', zorder=3)
ax.scatter(df['delay_ms'], df['cloud_p2p_avg'],
           color='#ED7D31', s=60, marker='s', label='Cloud P2P (VM1→VM2)', zorder=3)

# y=x ideal line
max_d = 220
ax.plot([0, max_d], [0, max_d], 'k--', alpha=0.4, label='y = x (ideal)')

ax.set_xlabel('Injected tc qdisc Delay (ms)', fontsize=12)
ax.set_ylabel('Measured Ping RTT (ms)', fontsize=12)
ax.set_title('Validation: Injected Delay vs Measured P2P RTT', fontsize=13)
ax.legend(fontsize=11)
ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig('analysis/fig10_validation.png', dpi=150)
plt.show()
```
