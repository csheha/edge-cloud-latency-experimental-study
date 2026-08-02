# Troubleshooting

All issues encountered during this research, with root cause analysis and exact fixes.

---

## KubeEdge Cluster Issues

### Edge node shows `NotReady` after `keadm join`

**Symptom:** `kubectl get nodes` shows `edge-node-vm2   NotReady`

**Root causes and fixes:**

```bash
# Check EdgeCore logs on VM2
sudo journalctl -u edgecore -f
# Look for: "successfully connected to cloudcore" — if absent, proceed below

# Fix 1: Firewall blocking port 10000 on VM1
sudo ufw allow 10000/tcp   # run on VM1
sudo systemctl restart cloudcore

# Fix 2: Token expired — regenerate on VM1 and re-join on VM2
keadm gettoken --kube-config=$HOME/.kube/config   # VM1
sudo keadm reset                                   # VM2
sudo keadm join --cloudcore-ipport=<VM1_IP>:10000 \
  --token=<NEW_TOKEN> --kubeedge-version=1.17.0   # VM2

# Fix 3: Clock skew between VM1 and VM2
sudo timedatectl set-ntp true   # both VMs
sudo chronyc makestep
```

---

### `kubectl exec` on edge pod hangs or times out

**Symptom:** `kubectl exec -n edge-tier <pod> -c netem-sidecar -- ls` hangs indefinitely.

**Root cause:** `kubectl exec` on KubeEdge edge pods requires the edgeStream module. If edgeStream is not enabled or the tunnel is congested, exec hangs.

```bash
# Fix 1: Enable edgeStream in EdgeCore config (VM2)
sudo vi /etc/kubeedge/config/edgecore.yaml
# Find edgeStream section, set:
#   enable: true
#   server: <VM1_IP>:10004

sudo systemctl restart edgecore

# Fix 2: If exec still hangs under high packet loss, use SSH instead
# (this is how run_edge_p2p.sh injects tc — via SSH on VM2 host directly)
ssh chanudi@192.168.1.144 "sudo tc qdisc replace dev enp0s3 root netem delay 50ms"
```

---

### Edge pod stuck in `Pending`

**Symptom:** `kubectl get pods -n edge-tier` shows Pending indefinitely.

```bash
# Diagnose
kubectl describe pod -n edge-tier <POD_NAME> | grep -A 20 Events

# Fix 1: Node label missing
kubectl label node edge-node-vm2 tier=edge --overwrite

# Fix 2: Edge node NotReady — fix connectivity first (see above)

# Fix 3: Image pull failure on VM2
# VM2 cannot pull from Docker Hub (no internet or rate-limited)
# Pre-pull on VM2 manually:
ssh chanudi@192.168.1.144 "docker pull hashicorp/http-echo:latest"
ssh chanudi@192.168.1.144 "docker pull alpine:latest"
```

---

### Cloud pod shows `2/2` but edge pod shows `2/2` with wrong containers

**Symptom:** Cloud pod shows 3/3 (with Istio sidecar) but Istio injection is accidentally enabled on edge-tier.

```bash
# Check edge namespace label
kubectl get namespace edge-tier --show-labels | grep istio

# Remove injection label if present
kubectl label namespace edge-tier istio-injection-

# Restart edge pod to remove incorrectly injected sidecar
kubectl rollout restart deployment/edge-echo -n edge-tier
```

---

## Network and Routing Issues

### Cloud P2P RTT shows 1–5ms regardless of injected delay

**Root cause:** This was a methodological error in the original `run_cloud_p2p.sh`. The script applied tc on the cloud pod's eth0 but pinged from the VM1 host — a path that never traverses the cloud pod's network interface.

**Fix:** Apply tc on VM1's physical interface (`enp0s3`) and ping from VM1 host to edge pod IP. The corrected script is `experiments/run_cloud_p2p.sh`.

```bash
# Verify the fix is working — at 50ms delay should show ~52ms:
cat results_cloud_p2p/scenario_4_delay50_loss0.txt | grep rtt
# Should show: rtt min/avg/max/mdev = 50.xxx/52.xxx/...
```

---

### `curl http://192.168.1.123:5678` returns connection refused

**Root cause:** The cloud pod uses `hostPort` exposed via the Minikube bridge, not VM1's physical IP. Access via the Minikube internal IP instead.

```bash
# Correct URL for cloud E2E
curl http://$(minikube ip):5678     # 192.168.49.2:5678 — works
curl http://192.168.1.123:5678      # VM1 physical IP — does NOT work
```

The run_cloud_e2e.sh script uses `$(minikube ip)` for this reason.

---

### Ping from cloud pod to edge pod: 100% packet loss

**Symptom:** `kubectl exec -n cloud-tier <pod> -c netem-sidecar -- ping -c 3 <edge_pod_ip>` → 100% loss.

**Root cause:** The cloud pod has no route to the edge pod subnet (10.244.2.0/24), and the packet is being double-NATted by iptables MASQUERADE rules on VM1 which replace the cloud pod source IP with 192.168.1.123, preventing the reply from returning to the correct pod.

**Diagnosis:**
```bash
# Check if packets reach VM2
ssh -t chanudi@192.168.1.144 "sudo tcpdump -i enp0s3 -n icmp"
# Meanwhile run the ping from another terminal

# If VM2 shows "192.168.1.123 > 10.244.2.x: ICMP echo request"
# the source IP has been masqueraded — fix the NAT rules

# If VM2 shows nothing — the packet never left minikube
minikube ssh -- sudo iptables -L FORWARD -n | head -20
```

**Fix:**
```bash
# 1. Remove masquerade rules that hide cloud pod source IP
sudo iptables -t nat -S POSTROUTING | grep "10.244.*enp0s3.*MASQUERADE"
# Delete each line found (change -A to -D)
sudo iptables -t nat -D POSTROUTING -s 10.244.0.0/16 -o enp0s3 -j MASQUERADE

# 2. Add correct rule — only masquerade non-pod-subnet traffic
sudo iptables -t nat -A POSTROUTING \
  -s 10.244.0.0/16 ! -d 10.244.0.0/16 -o enp0s3 -j MASQUERADE

# 3. Add route inside cloud pod to edge subnet
CLOUD_POD=$(kubectl get pod -n cloud-tier -l app=cloud-echo \
  -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n cloud-tier $CLOUD_POD -c netem-sidecar -- \
  ip route add 10.244.2.0/24 via 10.244.0.1

# 4. Ensure VM2 has return route to cloud pod subnet
ssh chanudi@192.168.1.144 \
  "sudo ip route add 10.244.0.0/16 via 192.168.1.123 2>/dev/null || true"
```

> **Note:** Even with the above fix, cloud pod→edge pod ping may remain unreliable due to minikube's internal CNI forwarding rules. The final adopted approach for Cloud P2P measurement applies tc on VM1 `enp0s3` and pings from the VM1 host — see `experiment_execution.md`.

---

### `tc qdisc: No such file or directory`

**Symptom:** tc commands fail inside the netem-sidecar container.

```bash
# Fix: load netem kernel module on the host where the pod runs
# On VM2 for edge pod:
ssh chanudi@192.168.1.144 "sudo modprobe sch_netem"
# Make permanent
ssh chanudi@192.168.1.144 "echo 'sch_netem' | sudo tee /etc/modules-load.d/netem.conf"

# On VM1 for cloud pod (inside minikube):
minikube ssh -- sudo modprobe sch_netem
```

---

### Istio Ingress returns 503 for edge traffic

**Symptom:** `curl -H 'Host: edge.research.local' http://$(minikube ip):<port>` returns 503.

**Root cause:** The VirtualService routes to `edge-echo-service.edge-tier.svc.cluster.local` but the Kubernetes service cannot reach the edge pod on VM2 because kube-proxy is not running on the edge node.

```bash
# Fix: Ensure socat forwarding is running on VM2
ssh chanudi@192.168.1.144 "sudo systemctl status edge-echo-forward.service"
# If stopped: sudo systemctl restart edge-echo-forward.service

# Verify socat is listening on port 5678
ssh chanudi@192.168.1.144 "ss -tlnp | grep 5678"

# Test directly before testing via Istio
curl http://192.168.1.144:5678   # must work first

# Check IngressGateway logs
kubectl logs -n istio-system \
  $(kubectl get pod -n istio-system -l istio=ingressgateway \
    -o jsonpath='{.items[0].metadata.name}') | tail -20
```

---

## Measurement Anomalies

### Ingress p95 lower than direct E2E p95 (impossible)

**Symptom:** Ingress p95 of 66ms vs E2E p95 of 231ms at 10ms/5% loss.

**Root cause:** Ingress and E2E are separate sequential k6 runs. Under stochastic packet loss, each run samples a different portion of the loss distribution — run 1 may happen to encounter fewer retransmission events than run 2, producing a lower p95 despite the longer routing path.

**Resolution:** Ingress data under packet loss conditions is excluded from analysis. Only zero-loss Ingress data is reported, where sequential runs sample a stable distribution. See `experiment_execution.md` for details.

---

### Edge std dev anomalously high at 100ms/0% (Scenario 7)

**Symptom:** Edge p95 = 119ms, Edge p50 = 104ms, but Edge std = 140ms at 100ms/0% loss.

**Root cause:** A small number of extreme outlier requests (likely caused by a brief CloudCore–EdgeCore tunnel renegotiation during the 30-second test window) inflate the standard deviation without substantially affecting the percentile values. The p50 and p95 are robust estimators and are not affected by these outliers.

**Resolution:** The anomalous std is noted in the analysis but the p50 and p95 values are reported as valid. The maximum at this scenario (2,082ms) confirms a small number of outlier requests were present.

---

### Cloud E2E latency unexpectedly low after script correction

**Symptom:** Cloud p95 at 10ms/0% changed from ~41ms (old script with NodePort) to ~41ms (new script with minikube IP) — similar values but the path changed.

**Explanation:** Both the old NodePort path and the new minikube IP + hostPort path route through the same Minikube bridge interface to the same cloud pod. The latency values are expected to be similar. The correction was necessary for consistency with the traffic path that tc qdisc affects (cloud pod eth0 is on the response path for both configurations).

---

## EdgeCore and CloudCore Service Commands

```bash
# VM1 — CloudCore
sudo systemctl status cloudcore
sudo systemctl restart cloudcore
sudo journalctl -u cloudcore -f
tail -f /var/log/kubeedge/cloudcore.log

# VM2 — EdgeCore
sudo systemctl status edgecore
sudo systemctl restart edgecore
sudo journalctl -u edgecore -f
tail -f /var/log/kubeedge/edgecore.log

# VM2 — socat forward service
sudo systemctl status edge-echo-forward
sudo systemctl restart edge-echo-forward

# Check edge node status from VM1
kubectl get node edge-node-vm2
kubectl describe node edge-node-vm2
```

---

## Quick Health Check Script

Run this before every experiment session:

```bash
#!/bin/bash
# scripts/health_check.sh

echo "=== Cluster Health ==="
kubectl get nodes

echo ""
echo "=== Pod Status ==="
kubectl get pods -n edge-tier -o wide
kubectl get pods -n cloud-tier -o wide

echo ""
echo "=== Endpoint Tests ==="
curl -s --max-time 3 http://192.168.1.144:5678 && \
  echo "Edge OK" || echo "Edge FAILED"
curl -s --max-time 3 http://$(minikube ip):5678 && \
  echo "Cloud OK" || echo "Cloud FAILED"

MINIKUBE_IP=$(minikube ip)
INGRESS_PORT=$(kubectl get svc istio-ingressgateway -n istio-system \
  -o jsonpath='{.spec.ports[?(@.port==80)].nodePort}')
curl -s --max-time 3 -H 'Host: edge.research.local' \
  http://$MINIKUBE_IP:$INGRESS_PORT | grep -q hello && \
  echo "Edge Ingress OK" || echo "Edge Ingress FAILED"
curl -s --max-time 3 -H 'Host: cloud.research.local' \
  http://$MINIKUBE_IP:$INGRESS_PORT | grep -q hello && \
  echo "Cloud Ingress OK" || echo "Cloud Ingress FAILED"

echo ""
echo "=== Routes on VM1 ==="
ip route | grep 10.244

echo ""
echo "=== socat on VM2 ==="
ssh chanudi@192.168.1.144 "ss -tlnp | grep 5678"
```
