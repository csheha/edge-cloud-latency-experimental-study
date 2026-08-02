# Experiment Execution

How to run all six experiment scripts across the 12 network degradation scenarios.

## Experimental Design

**4 × 3 matrix = 12 scenarios × 6 experiment types = 72 result files**

| Delay Level | 0% Loss | 5% Loss | 10% Loss |
|-------------|---------|---------|----------|
| 10ms | Sc1 | Sc2 | Sc3 |
| 50ms | Sc4 | Sc5 | Sc6 |
| 100ms | Sc7 | Sc8 | Sc9 |
| 200ms | Sc10 | Sc11 | Sc12 |

## Pre-Run Checklist

Run this before starting any experiment session:

```bash
# 1. Both nodes Ready
kubectl get nodes
# NAME            STATUS   ROLES
# minikube        Ready    control-plane
# edge-node-vm2   Ready    agent,edge

# 2. Pods running on correct nodes
kubectl get pods -n edge-tier -o wide   # NODE: edge-node-vm2
kubectl get pods -n cloud-tier -o wide  # NODE: minikube

# 3. Record current pod names (they change on restart)
EDGE_POD=$(kubectl get pod -n edge-tier -l app=edge-echo \
  -o jsonpath='{.items[0].metadata.name}')
CLOUD_POD=$(kubectl get pod -n cloud-tier -l app=cloud-echo \
  -o jsonpath='{.items[0].metadata.name}')
echo "Edge pod: $EDGE_POD"
echo "Cloud pod: $CLOUD_POD"

# 4. Test endpoints
curl http://192.168.1.144:5678          # → hello from edge (VM2)
curl http://$(minikube ip):5678         # → hello from cloud (VM1)

# 5. Test Istio ingress
MINIKUBE_IP=$(minikube ip)
INGRESS_PORT=$(kubectl get svc istio-ingressgateway -n istio-system \
  -o jsonpath='{.spec.ports[?(@.port==80)].nodePort}')
curl -H 'Host: edge.research.local' http://$MINIKUBE_IP:$INGRESS_PORT
curl -H 'Host: cloud.research.local' http://$MINIKUBE_IP:$INGRESS_PORT
```

---

## Experiment 1 — Edge End-to-End Latency

**Script:** `experiments/run_edge_e2e.sh`  
**Method:** k6 from VM1 to VM2 host port 5678 (socat → edge pod). tc qdisc delay applied on edge pod eth0 via kubectl exec through CloudCore–EdgeCore tunnel.  
**Output:** `results_edge_e2e/` — 12 JSON files

```bash
chmod +x experiments/run_edge_e2e.sh
./experiments/run_edge_e2e.sh
```

**Expected duration:** ~15 minutes  
**Verify after:** `ls results_edge_e2e/ | wc -l` → 12

---

## Experiment 2 — Edge Pod-to-Pod Latency

**Script:** `experiments/run_edge_p2p.sh`  
**Method:** ping from inside edge pod (VM2) to cloud pod IP on VM1. tc delay applied on edge pod eth0. Crosses real inter-VM network.  
**Output:** `results_edge_p2p/` — 12 TXT files (ping output)

```bash
./experiments/run_edge_p2p.sh
```

**Expected duration:** ~8 minutes  
**Verify after:** `cat results_edge_p2p/scenario_4_delay50_loss0.txt | grep rtt`  
Should show ~57ms RTT at 50ms injected delay.

---

## Experiment 3 — Edge Ingress Latency

**Script:** `experiments/run_edge_ingress.sh`  
**Method:** k6 to Istio IngressGateway with `Host: edge.research.local`. tc on edge pod eth0.  
**Output:** `results_edge_ingress/` — 12 JSON files

```bash
./experiments/run_edge_ingress.sh
```

**Note:** Run this immediately after Experiment 1 without restarting the edge pod, so tc baselines are consistent.

---

## Experiment 4 — Cloud End-to-End Latency

**Script:** `experiments/run_cloud_e2e.sh`  
**Method:** k6 from VM1 to `$(minikube ip):5678` (hostPort). tc delay applied on cloud pod eth0 via kubectl exec.  
**Output:** `results_cloud_e2e/` — 12 JSON files

```bash
./experiments/run_cloud_e2e.sh
```

**Verify first:** `curl http://$(minikube ip):5678` must return `hello from cloud (VM1)`

---

## Experiment 5 — Cloud Pod-to-Pod Latency

**Script:** `experiments/run_cloud_p2p.sh`  
**Method:** tc delay applied on VM1 host interface `enp0s3` (not cloud pod eth0 — see methodology notes). ping from VM1 host to edge pod IP on VM2.  
**Output:** `results_cloud_p2p/` — 12 TXT files

```bash
./experiments/run_cloud_p2p.sh
```

**⚠️ Important:** This script applies tc to VM1's `enp0s3` interface, which slows down your SSH session and kubectl commands during the test. This is expected — tc resets automatically between scenarios.

**Verify results:** `cat results_cloud_p2p/scenario_4_delay50_loss0.txt | grep rtt`  
Should show ~52ms (50ms injected + ~2ms real RTT). If it shows ~2ms the tc is not applying correctly.

---

## Experiment 6 — Cloud Ingress Latency

**Script:** `experiments/run_cloud_ingress.sh`  
**Method:** k6 to Istio IngressGateway with `Host: cloud.research.local`. tc on cloud pod eth0.  
**Output:** `results_cloud_ingress/` — 12 JSON files

```bash
./experiments/run_cloud_ingress.sh
```

---

## Run All Six in Order

```bash
chmod +x experiments/run_*.sh

./experiments/run_edge_e2e.sh
./experiments/run_edge_p2p.sh
./experiments/run_edge_ingress.sh
./experiments/run_cloud_e2e.sh
./experiments/run_cloud_p2p.sh
./experiments/run_cloud_ingress.sh
```

---

## Verify All 72 Result Files

```bash
echo "Edge E2E:     $(ls results_edge_e2e/ | wc -l)/12"
echo "Edge P2P:     $(ls results_edge_p2p/ | wc -l)/12"
echo "Edge Ingress: $(ls results_edge_ingress/ | wc -l)/12"
echo "Cloud E2E:    $(ls results_cloud_e2e/ | wc -l)/12"
echo "Cloud P2P:    $(ls results_cloud_p2p/ | wc -l)/12"
echo "Cloud Ingress:$(ls results_cloud_ingress/ | wc -l)/12"
```

All six lines must show `12/12`.

---

## Extract Results to CSV

```bash
python3 analysis/extract_all_results.py
# Produces: analysis/results_summary.csv
```

The CSV contains p50, p95, p99, mean, std, min, max, and throughput for all 12 scenarios × 2 architectures × 3 latency types.

---

## Methodology Notes

### Cloud P2P Correction

The original `run_cloud_p2p.sh` applied tc on the cloud pod's eth0 interface and measured ping from the VM1 host. This was incorrect because the ping traffic never traversed the cloud pod's network interface, resulting in Cloud P2P RTT values of 1–5ms regardless of injected delay.

The corrected script applies tc on VM1's physical interface `enp0s3` and pings from the VM1 host to the edge pod IP on VM2. This produces Cloud P2P RTT values that track the injected delay (measured overhead: 2–33ms above injected value).

### Ingress Under Packet Loss

Ingress and direct E2E measurements are collected in separate sequential k6 runs. Under stochastic packet loss conditions, each run samples a different portion of the loss distribution, making direct comparison of Ingress p95 vs E2E p95 unreliable. Ingress data under packet loss conditions is therefore excluded from the analysis; only 0% loss Ingress data is reported.
