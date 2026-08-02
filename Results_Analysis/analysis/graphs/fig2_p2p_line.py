# graphs/fig2_p2p_line.py
import pandas as pd, matplotlib.pyplot as plt, numpy as np
 
df = pd.read_csv('analysis/results_summary.csv')
 
fig, axes = plt.subplots(1, 2, figsize=(14, 6))
 
for ax, loss, title in zip(axes, [0, 5], ['0% Packet Loss', '5% Packet Loss']):
    sub = df[df['loss_pct'] == loss]
    ax.plot(sub['delay_ms'], sub['edge_p2p_avg'],  'b-o', label='Edge P2P', linewidth=2, markersize=7)
    ax.plot(sub['delay_ms'], sub['cloud_p2p_avg'], 'r-s', label='Cloud P2P', linewidth=2, markersize=7)
    ax.plot(sub['delay_ms'], sub['delay_ms'],      'k--', label='Ideal (injected)', linewidth=1, alpha=0.5)
    ax.set_xlabel('Injected Delay (ms)', fontsize=11, fontweight='bold')
    ax.set_ylabel('Measured RTT (ms)', fontsize=11, fontweight='bold')
    ax.set_title(f'P2P Latency — {title}', fontsize=12, fontweight='bold')
    ax.legend(fontsize=10)
    ax.grid(linestyle='--', alpha=0.5)
    ax.set_xticks([10, 50, 100, 200])
 
fig.suptitle('Figure 2: Pod-to-Pod Network Latency vs Injected Delay', fontsize=14, fontweight='bold', y=1.02)
plt.tight_layout()
plt.savefig('analysis/figures/fig2_p2p_line.png', dpi=300, bbox_inches='tight')
plt.show()