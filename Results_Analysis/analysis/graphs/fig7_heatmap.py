# graphs/fig7_heatmap.py
import pandas as pd, matplotlib.pyplot as plt, numpy as np, seaborn as sns
 
df = pd.read_csv('analysis/results_summary.csv')
 
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
 
for ax, col, title in zip(axes,
    ['edge_e2e_p95', 'cloud_e2e_p95'],
    ['Edge (VM2)', 'Cloud (VM1)']):
 
    matrix = df.pivot_table(index='delay_ms', columns='loss_pct', values=col)
    sns.heatmap(matrix, ax=ax, annot=True, fmt='.0f', cmap='YlOrRd',
                cbar_kws={'label': 'P95 Latency (ms)'},
                linewidths=0.5, linecolor='white')
    ax.set_title(f'{title} P95 Latency Heatmap', fontsize=12, fontweight='bold')
    ax.set_xlabel('Packet Loss (%)', fontsize=11)
    ax.set_ylabel('Injected Delay (ms)', fontsize=11)
    ax.invert_yaxis()
 
fig.suptitle('Figure 7: P95 Latency Heatmap — 4×3 Experimental Matrix', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('analysis/figures/fig7_heatmap.png', dpi=300, bbox_inches='tight')
plt.show()