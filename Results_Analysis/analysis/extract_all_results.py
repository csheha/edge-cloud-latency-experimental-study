# analysis/extract_all_results.py
# Run this FIRST — generates results_summary.csv used by all graph scripts
 
import json, os, csv, numpy as np
 
DELAYS  = [10, 10, 10, 50, 50, 50, 100, 100, 100, 200, 200, 200]
LOSSES  = [0,  5,  10,  0,  5, 10,   0,   5,  10,   0,   5,  10]
SCENARIOS = list(range(1, 13))
 
def extract_latencies(filepath):
    """Extract all individual latency values from k6 JSON file."""
    latencies = []
    if not os.path.exists(filepath): return latencies
    with open(filepath) as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                if (obj.get('type') == 'Point' and
                        obj.get('metric') == 'http_req_duration'):
                    latencies.append(obj['data']['value'])
            except: continue
    return latencies
 
def compute_stats(values):
    """Compute all required statistics for a list of values."""
    if not values: return {k: None for k in ['mean','median','min','max','std','p95','p99','count']}
    a = np.array(values)
    return {
        'mean':   round(float(np.mean(a)),   3),
        'median': round(float(np.median(a)), 3),
        'min':    round(float(np.min(a)),    3),
        'max':    round(float(np.max(a)),    3),
        'std':    round(float(np.std(a)),    3),
        'p95':    round(float(np.percentile(a, 95)), 3),
        'p99':    round(float(np.percentile(a, 99)), 3),
        'count':  len(a),
    }
 
def extract_ping(filepath):
    """Extract ping RTT statistics from ping TXT file."""
    if not os.path.exists(filepath): return None
    with open(filepath) as f:
        for line in f:
            if 'rtt min/avg/max' in line or 'round-trip' in line:
                parts = line.split('=')[-1].strip().split('/')
                return {
                    'min': float(parts[0]),
                    'avg': float(parts[1]),
                    'max': float(parts[2]),
                    'std': float(parts[3].split()[0])
                }
    return None
 
def extract_throughput(filepath):
    """Extract requests per second from k6 JSON file."""
    if not os.path.exists(filepath): return None
    counts = []
    with open(filepath) as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                if (obj.get('type') == 'Point' and
                        obj.get('metric') == 'http_reqs'):
                    counts.append(obj['data']['value'])
            except: continue
    return round(sum(counts) / 30.0, 2) if counts else None  # 30s duration
 
rows = []
for i, sc in enumerate(SCENARIOS):
    d, l = DELAYS[i], LOSSES[i]
 
    # E2E paths
    ee_edge  = f'results_edge_e2e/scenario_{sc}_delay{d}ms_loss{l}pct.json'
    ee_cloud = f'results_cloud_e2e/scenario_{sc}_delay{d}ms_loss{l}pct.json'
    ei_edge  = f'results_edge_ingress/scenario_{sc}.json'
    ei_cloud = f'results_cloud_ingress/scenario_{sc}.json'
    p2p_edge = f'results_edge_p2p/scenario_{sc}_delay{d}_loss{l}.txt'
    p2p_cld  = f'results_cloud_p2p/scenario_{sc}_delay{d}_loss{l}.txt'
 
    edge_e2e_vals  = extract_latencies(ee_edge)
    cloud_e2e_vals = extract_latencies(ee_cloud)
    edge_ing_vals  = extract_latencies(ei_edge)
    cloud_ing_vals = extract_latencies(ei_cloud)
 
    edge_e2e  = compute_stats(edge_e2e_vals)
    cloud_e2e = compute_stats(cloud_e2e_vals)
    edge_ing  = compute_stats(edge_ing_vals)
    cloud_ing = compute_stats(cloud_ing_vals)
 
    ping_edge  = extract_ping(p2p_edge)
    ping_cloud = extract_ping(p2p_cld)
 
    tput_edge  = extract_throughput(ee_edge)
    tput_cloud = extract_throughput(ee_cloud)
 
    row = {
        'scenario': sc, 'delay_ms': d, 'loss_pct': l,
        'label': f'{d}ms/{l}%',
        # E2E stats
        'edge_e2e_p50':  edge_e2e['median'], 'edge_e2e_p95':  edge_e2e['p95'],
        'edge_e2e_p99':  edge_e2e['p99'],    'edge_e2e_mean': edge_e2e['mean'],
        'edge_e2e_std':  edge_e2e['std'],     'edge_e2e_min':  edge_e2e['min'],
        'edge_e2e_max':  edge_e2e['max'],
        'cloud_e2e_p50': cloud_e2e['median'],'cloud_e2e_p95': cloud_e2e['p95'],
        'cloud_e2e_p99': cloud_e2e['p99'],   'cloud_e2e_mean':cloud_e2e['mean'],
        'cloud_e2e_std': cloud_e2e['std'],    'cloud_e2e_min': cloud_e2e['min'],
        'cloud_e2e_max': cloud_e2e['max'],
        # Ingress stats
        'edge_ing_p95':  edge_ing['p95'],    'cloud_ing_p95': cloud_ing['p95'],
        'edge_ing_mean': edge_ing['mean'],   'cloud_ing_mean':cloud_ing['mean'],
        # P2P stats
        'edge_p2p_avg':  ping_edge['avg']  if ping_edge  else None,
        'cloud_p2p_avg': ping_cloud['avg'] if ping_cloud else None,
        'edge_p2p_min':  ping_edge['min']  if ping_edge  else None,
        'cloud_p2p_min': ping_cloud['min'] if ping_cloud else None,
        # Throughput
        'edge_throughput':  tput_edge,
        'cloud_throughput': tput_cloud,
    }
    rows.append(row)
    print(f'Sc{sc:2d} | {d}ms {l}% | Edge E2E p95={edge_e2e["p95"]} | Cloud E2E p95={cloud_e2e["p95"]}')
 
# Write master CSV
if rows:
    with open('analysis/results_summary.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print('\nSaved: analysis/results_summary.csv')