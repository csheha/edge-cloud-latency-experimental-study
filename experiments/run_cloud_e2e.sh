#!/bin/bash
# experiments/run_cloud_e2e.sh
# Measures END-TO-END latency: client (VM1) -> cloud pod (VM1) -> client
# tc delay applied on cloud pod eth0 via kubectl exec
# k6 target is minikube IP + hostPort 5678 (confirmed working)

set -e

MINIKUBE_IP=$(minikube ip)         # 192.168.49.2 — reachable from VM1 host
CLOUD_PORT="5678"                  # hostPort on minikube node
CLOUD_URL="http://${MINIKUBE_IP}:${CLOUD_PORT}"

CLOUD_POD=$(kubectl get pod -n cloud-tier -l app=cloud-echo \
  -o jsonpath='{.items[0].metadata.name}')

RESULTS_DIR="./results_cloud_e2e"
mkdir -p $RESULTS_DIR

echo "=================================================="
echo " Cloud End-to-End Latency — 12 Scenarios"
echo "=================================================="
echo " Cloud Pod : $CLOUD_POD (on VM1)"
echo " Cloud URL : $CLOUD_URL"

# Sanity check
curl -s --max-time 3 $CLOUD_URL | grep -q 'hello' && \
  echo "URL OK — hello from cloud" || \
  { echo "ERROR: $CLOUD_URL not responding"; exit 1; }

# Reset tc
kubectl exec -n cloud-tier $CLOUD_POD -c netem-sidecar -- \
  tc qdisc del dev eth0 root 2>/dev/null || true
kubectl exec -n cloud-tier $CLOUD_POD -c netem-sidecar -- \
  tc qdisc add dev eth0 root netem delay 0ms

DELAYS=(10 50 100 200)
LOSSES=(0 5 10)
SCENARIO=1

for DELAY in "${DELAYS[@]}"; do
  for LOSS in "${LOSSES[@]}"; do

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo " Scenario $SCENARIO | Delay=${DELAY}ms | Loss=${LOSS}%"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    kubectl exec -n cloud-tier $CLOUD_POD -c netem-sidecar -- \
      tc qdisc replace dev eth0 root netem delay ${DELAY}ms loss ${LOSS}%

    sleep 3

    OUTFILE="$RESULTS_DIR/scenario_${SCENARIO}_delay${DELAY}ms_loss${LOSS}pct.json"

    k6 run -e TARGET_URL=$CLOUD_URL \
           --out json=$OUTFILE \
           experiments/load_test.js

    echo " Saved -> $OUTFILE"
    SCENARIO=$((SCENARIO + 1))
    sleep 5

  done
done

kubectl exec -n cloud-tier $CLOUD_POD -c netem-sidecar -- \
  tc qdisc del dev eth0 root

echo ""
echo "All 12 cloud end-to-end scenarios complete."
