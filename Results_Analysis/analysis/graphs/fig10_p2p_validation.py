# graphs/fig10_p2p_validation.py
import pandas as pd, matplotlib.pyplot as plt, numpy as np
 
df = pd.read_csv('analysis/results_summary.csv')
df_clean = df.dropna(subset=['edge_p2p_avg','cloud_p2p_avg'])
 
fig, ax = plt.subplots(figsize=(8, 8))
 
ax.scatter(df_clean['delay_ms'], df_clean['edge_p2p_avg'],
           label='Edge P2P', color='#2196F3', s=80, zorder=5, marker='o')
ax.scatter(df_clean['delay_ms'], df_clean['cloud_p2p_avg'],
           label='Cloud P2P', color='#FF5722', s=80, zorder=5, marker='s')
 
# Perfect correlation line
ax.plot([0, 210], [0, 210], 'k--', alpha=0.4, label='Ideal (y=x)', linewidth=1.5)
 
ax.set_xlabel('Injected Delay (ms)', fontsize=12, fontweight='bold')
ax.set_ylabel('Measured RTT (ms)', fontsize=12, fontweight='bold')
ax.set_title('Figure 10: Validation — Injected vs Measured Delay', fontsize=13, fontweight='bold')
ax.legend(fontsize=11)
ax.grid(linestyle='--', alpha=0.4)
plt.tight_layout()
plt.savefig('analysis/figures/fig10_p2p_validation.png', dpi=300, bbox_inches='tight')
plt.show()