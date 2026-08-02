# graphs/fig8_throughput.py
import pandas as pd, matplotlib.pyplot as plt, numpy as np
 
df = pd.read_csv('analysis/results_summary.csv')
labels = df['label'].tolist()
x = np.arange(len(labels))
width = 0.35
 
fig, ax = plt.subplots(figsize=(14, 6))
ax.bar(x - width/2, df['edge_throughput'],  width, label='Edge',  color='#2196F3', alpha=0.85)
ax.bar(x + width/2, df['cloud_throughput'], width, label='Cloud', color='#FF5722', alpha=0.85)
 
ax.set_xlabel('Scenario (Delay / Packet Loss)', fontsize=12, fontweight='bold')
ax.set_ylabel('Throughput (requests/second)', fontsize=12, fontweight='bold')
ax.set_title('Figure 8: HTTP Throughput — Edge vs Cloud (10 VUs, 30s)', fontsize=13, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=9)
ax.legend(fontsize=11)
ax.grid(axis='y', linestyle='--', alpha=0.5)
plt.tight_layout()
plt.savefig('analysis/figures/fig8_throughput.png', dpi=300, bbox_inches='tight')
plt.show()