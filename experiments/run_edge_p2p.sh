#!/bin/bash
# experiments/run_edge_p2p.sh
# Measures POD-TO-POD latency: VM2 (edge) -> cloud pod IP (VM1)
# Uses SSH to VM2 host instead of kubectl exec (avoids edgeStream protocol errors)
# Applies tc delay on VM2's main interface (enp0s3)
# Requires: route fix on VM1 — 10.244.0.0/24 via minikube IP (see cloud-pod-route.service)

set -e

VM2_IP="192.168.1.144"
VM2_IFACE="enp0s3"

EDGE_POD=$(kubectl get pod -n edge-tier -l app=edge-echo \
  -o jsonpath='{.items[0].metadata.name}')

# Get CURRENT cloud pod IP fresh each run (it changes on pod restart)
CLOUD_POD_IP=$(kubectl get pod -n cloud-tier -l app=cloud-echo \
  -o jsonpath='{.items[0].status.podIP}')

if [ -z "$CLOUD_POD_IP" ]; then
  echo "ERROR: Cloud pod IP is empty. Check: kubectl get pod -n cloud-tier -o wide"
  exit 1
fi

RESULTS_DIR="./results_edge_p2p"
mkdir -p $RESULTS_DIR

echo "=================================================="
echo " Edge Pod-to-Pod Ping — 12 Scenarios"
echo " Pinging FROM: VM2 host ($VM2_IP)"
echo " Pinging TO  : $CLOUD_POD_IP (cloud pod on VM1)"
echo "=================================================="

# ── Sanity check before starting ──────────────────────────────────────────
echo "Verifying VM2 can reach cloud pod..."
if ! ssh chanudi@$VM2_IP "ping -c 2 -W 2 $CLOUD_POD_IP" >/dev/null 2>&1; then
  echo "ERROR: VM2 cannot reach cloud pod at $CLOUD_POD_IP"
  echo "Check VM1 route: ip route | grep 10.244.0"
  echo "Check VM1 systemd service: sudo systemctl status cloud-pod-route.service"
  exit 1
fi
echo "Connectivity OK"

apply_tc() {
  local DELAY=$1 LOSS=$2
  ssh chanudi@$VM2_IP \
    "sudo tc qdisc replace dev $VM2_IFACE root netem delay ${DELAY}ms loss ${LOSS}%"
}

reset_tc() {
  ssh chanudi@$VM2_IP \
    "sudo tc qdisc del dev $VM2_IFACE root 2>/dev/null || true"
}

ping_from_vm2() {
  local TARGET_IP=$1 OUTFILE=$2
  ssh chanudi@$VM2_IP "ping -c 20 $TARGET_IP" > $OUTFILE 2>&1
}

reset_tc

DELAYS=(10 50 100 200)
LOSSES=(0 5 10)
SCENARIO=1

for DELAY in "${DELAYS[@]}"; do
  for LOSS in "${LOSSES[@]}"; do

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo " Scenario $SCENARIO | Delay=${DELAY}ms | Loss=${LOSS}%"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    apply_tc $DELAY $LOSS
    sleep 2

    OUTFILE="$RESULTS_DIR/scenario_${SCENARIO}_delay${DELAY}_loss${LOSS}.txt"

    ping_from_vm2 $CLOUD_POD_IP $OUTFILE

    echo " Saved -> $OUTFILE"
    SCENARIO=$((SCENARIO + 1))
    sleep 3

  done
done

reset_tc
echo ""
echo "All 12 edge pod-to-pod scenarios complete."
