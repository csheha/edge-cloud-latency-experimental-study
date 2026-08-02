# graphs/fig3_ingress_overhead.py
import pandas as pd, matplotlib.pyplot as plt, numpy as np
 
df = pd.read_csv('analysis/results_summary.csv')
labels = df['label'].tolist()
x = np.arange(len(labels))
width = 0.2
 
fig, ax = plt.subplots(figsize=(14, 7))
 
ax.bar(x - 1.5*width, df['edge_e2e_p95'],  width, label='Edge Direct',   color='#2196F3', alpha=0.85)
ax.bar(x - 0.5*width, df['edge_ing_p95'],  width, label='Edge Ingress',  color='#90CAF9', alpha=0.85)
ax.bar(x + 0.5*width, df['cloud_e2e_p95'], width, label='Cloud Direct',  color='#FF5722', alpha=0.85)
ax.bar(x + 1.5*width, df['cloud_ing_p95'], width, label='Cloud Ingress', color='#FFAB91', alpha=0.85)
 
ax.set_xlabel('Scenario (Delay / Packet Loss)', fontsize=12, fontweight='bold')
ax.set_ylabel('P95 Latency (ms)', fontsize=12, fontweight='bold')
ax.set_title('Figure 3: Direct vs Istio Ingress Latency — Edge vs Cloud', fontsize=13, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=9)
ax.legend(fontsize=10, loc='upper left')
ax.grid(axis='y', linestyle='--', alpha=0.5)
plt.tight_layout()
plt.savefig('analysis/figures/fig3_ingress_overhead.png', dpi=300, bbox_inches='tight')
plt.show()