# graphs/fig5_boxplot.py
import json, os, matplotlib.pyplot as plt, numpy as np
 
DELAYS=[10,10,10,50,50,50,100,100,100,200,200,200]
LOSSES=[0,5,10,0,5,10,0,5,10,0,5,10]
 
def get_latencies(folder, sc, d, l):
    f = f'{folder}/scenario_{sc}_delay{d}ms_loss{l}pct.json'
    vals = []
    if not os.path.exists(f): return vals
    with open(f) as fh:
        for line in fh:
            try:
                obj = json.loads(line)
                if obj.get('metric') == 'http_req_duration' and obj.get('type') == 'Point':
                    vals.append(obj['data']['value'])
            except: pass
    return vals
 
edge_data, cloud_data, xlabels = [], [], []
for i in range(12):
    sc, d, l = i+1, DELAYS[i], LOSSES[i]
    ev = get_latencies('results_edge_e2e', sc, d, l)
    cv = get_latencies('results_cloud_e2e', sc, d, l)
    if ev and cv:
        edge_data.append(ev)
        cloud_data.append(cv)
        xlabels.append(f'{d}ms\n{l}%')
 
fig, axes = plt.subplots(1, 2, figsize=(16, 7), sharey=True)
 
for ax, data, title, color in zip(axes, [edge_data, cloud_data],
                                   ['Edge (VM2)', 'Cloud (VM1)'],
                                   ['#2196F3', '#FF5722']):
    bp = ax.boxplot(
    data,
    patch_artist=True,
    tick_labels=xlabels,
    notch=False,
    medianprops=dict(color='black', linewidth=2)
)
    for patch in bp['boxes']:
        patch.set_facecolor(color)
        patch.set_alpha(0.6)
    ax.set_xlabel('Scenario (Delay / Loss)', fontsize=11, fontweight='bold')
    ax.set_ylabel('Latency (ms)', fontsize=11, fontweight='bold')
    ax.set_title(f'{title} Latency Distribution', fontsize=12, fontweight='bold')
    ax.grid(axis='y', linestyle='--', alpha=0.4)
 
fig.suptitle('Figure 5: Latency Distribution — Edge vs Cloud (All 12 Scenarios)', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('analysis/figures/fig5_boxplot.png', dpi=300, bbox_inches='tight')
plt.show()