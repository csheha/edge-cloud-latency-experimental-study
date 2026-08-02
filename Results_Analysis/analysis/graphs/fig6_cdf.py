# graphs/fig6_cdf.py
import json, os, matplotlib.pyplot as plt, numpy as np
 
def get_latencies(filepath):
    vals = []
    if not os.path.exists(filepath): return vals
    with open(filepath) as f:
        for line in f:
            try:
                obj = json.loads(line)
                if obj.get('metric') == 'http_req_duration' and obj.get('type') == 'Point':
                    vals.append(obj['data']['value'])
            except: pass
    return vals
 
# Use scenario 1 (10ms, 0% loss) as baseline
edge_vals  = get_latencies('results_edge_e2e/scenario_1_delay10ms_loss0pct.json')
cloud_vals = get_latencies('results_cloud_e2e/scenario_1_delay10ms_loss0pct.json')
 
fig, ax = plt.subplots(figsize=(10, 6))
 
for vals, label, color in [
    (edge_vals,  'Edge (VM2)',  '#2196F3'),
    (cloud_vals, 'Cloud (VM1)', '#FF5722'),
]:
    if vals:
        sorted_vals = np.sort(vals)
        cdf = np.arange(1, len(sorted_vals)+1) / len(sorted_vals)
        ax.plot(sorted_vals, cdf, linewidth=2.5, label=label, color=color)
 
# SLA reference lines
for sla, style in [(100,'--'),(200,':')]:
    ax.axvline(sla, color='gray', linestyle=style, alpha=0.7, label=f'{sla}ms SLA')
ax.axhline(0.95, color='red', linestyle=':', alpha=0.5, label='95th percentile')
 
ax.set_xlabel('Latency (ms)', fontsize=12, fontweight='bold')
ax.set_ylabel('Cumulative Probability', fontsize=12, fontweight='bold')
ax.set_title('Figure 6: CDF of E2E Latency — Baseline Scenario (10ms delay, 0% loss)', fontsize=13, fontweight='bold')
ax.legend(fontsize=10)
ax.grid(linestyle='--', alpha=0.4)
ax.set_xlim(left=0)
ax.set_ylim(0, 1.05)
plt.tight_layout()
plt.savefig('analysis/figures/fig6_cdf.png', dpi=300, bbox_inches='tight')
plt.show()