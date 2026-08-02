# analysis/run_all_graphs.py
# Run this after extract_all_results.py to generate all figures
 
import os, subprocess, sys
 
os.makedirs('analysis/figures', exist_ok=True)
 
scripts = [
    'graphs/fig1_e2e_bar.py',
    'graphs/fig2_p2p_line.py',
    'graphs/fig3_ingress_overhead.py',
    'graphs/fig4_packet_loss.py',
    'graphs/fig5_boxplot.py',
    'graphs/fig6_cdf.py',
    'graphs/fig7_heatmap.py',
    'graphs/fig8_throughput.py',
    'graphs/fig10_p2p_validation.py',
]
 
for script in scripts:
    if os.path.exists(script):
        print(f'Running {script}...')
        result = subprocess.run([sys.executable, script], capture_output=True, text=True)
        if result.returncode == 0:
            print(f'  OK — {script}')
        else:
            print(f'  ERROR — {script}:')
            print(result.stderr[:200])
    else:
        print(f'  SKIP — {script} not found')
 
print('\nAll graphs complete. Check analysis/figures/')
print('Files generated:')
for f in sorted(os.listdir('analysis/figures')):
    size = os.path.getsize(f'analysis/figures/{f}')
    print(f'  {f:40s}  {size:,} bytes')