# graphs/fig1_e2e_bar.py
import pandas as pd, matplotlib.pyplot as plt, numpy as np
 
df = pd.read_csv('analysis/results_summary.csv')
labels = df['label'].tolist()
x = np.arange(len(labels))
width = 0.35
 
fig, ax = plt.subplots(figsize=(14, 6))
bars1 = ax.bar(x - width/2, df['edge_e2e_p95'],  width, label='Edge (VM2)',  color='#2196F3', alpha=0.85, edgecolor='#1565C0')
bars2 = ax.bar(x + width/2, df['cloud_e2e_p95'], width, label='Cloud (VM1)', color='#FF5722', alpha=0.85, edgecolor='#BF360C')
 
ax.set_xlabel('Scenario (Delay / Packet Loss)', fontsize=12, fontweight='bold')
ax.set_ylabel('P95 Latency (ms)', fontsize=12, fontweight='bold')
ax.set_title('Figure 1: P95 End-to-End Latency — Edge vs Cloud', fontsize=14, fontweight='bold', pad=15)
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=9)
ax.legend(fontsize=11, loc='upper left')
ax.grid(axis='y', linestyle='--', alpha=0.5)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.0f}ms'))
 
# Add value labels on bars
for bar in bars1:
    h = bar.get_height()
    ax.text(bar.get_x()+bar.get_width()/2, h+5, f'{h:.0f}', ha='center', va='bottom', fontsize=7, color='#1565C0')
for bar in bars2:
    h = bar.get_height()
    ax.text(bar.get_x()+bar.get_width()/2, h+5, f'{h:.0f}', ha='center', va='bottom', fontsize=7, color='#BF360C')
 
plt.tight_layout()
plt.savefig('analysis/figures/fig1_e2e_bar.png', dpi=300, bbox_inches='tight')
plt.savefig('analysis/figures/fig1_e2e_bar.pdf', bbox_inches='tight')
plt.show()
print('Saved fig1_e2e_bar.png and .pdf')