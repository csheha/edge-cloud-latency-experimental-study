# graphs/fig4_packet_loss_effect.py
import pandas as pd, matplotlib.pyplot as plt
 
df = pd.read_csv('analysis/results_summary.csv')
 
colors = {'#2196F3':'Edge 10ms','#1976D2':'Edge 50ms','#0D47A1':'Edge 100ms','#01579B':'Edge 200ms'}
delays = [10, 50, 100, 200]
markers = ['o','s','^','D']
 
fig, axes = plt.subplots(1, 2, figsize=(14, 6))
 
for ax, col, arch in zip(axes, ['edge_e2e_p95','cloud_e2e_p95'], ['Edge','Cloud']):
    for delay, marker in zip(delays, markers):
        sub = df[df['delay_ms'] == delay].sort_values('loss_pct')
        ax.plot(sub['loss_pct'], sub[col], f'-{marker}',
                label=f'{delay}ms delay', linewidth=2, markersize=8)
    ax.set_xlabel('Packet Loss (%)', fontsize=11, fontweight='bold')
    ax.set_ylabel('P95 Latency (ms)', fontsize=11, fontweight='bold')
    ax.set_title(f'{arch} — Latency vs Packet Loss', fontsize=12, fontweight='bold')
    ax.set_xticks([0, 5, 10])
    ax.legend(fontsize=9)
    ax.grid(linestyle='--', alpha=0.5)
 
fig.suptitle('Figure 4: Effect of Packet Loss on Application Latency', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('analysis/figures/fig4_packet_loss.png', dpi=300, bbox_inches='tight')
plt.show()