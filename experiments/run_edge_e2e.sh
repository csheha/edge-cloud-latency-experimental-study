#!/bin/bash
# experiments/run_edge_e2e.sh
# Applies tc delay on VM2's main interface (enp0s3) via SSH

set -e

VM2_IP="192.168.1.144"
VM2_IFACE="enp0s3"          # VM2's main network interface
EDGE_PORT="5678"
EDGE_URL="http://${VM2_IP}:${EDGE_PORT}"

EDGE_POD=$(kubectl get pod -n edge-tier -l app=edge-echo \
  -o jsonpath='{.items[0].metadata.name}')

RESULTS_DIR="./results_edge_e2e"
mkdir -p $RESULTS_DIR

echo "=================================================="
echo " Edge End-to-End Latency — 12 Scenarios"
echo "=================================================="
echo " Edge Pod : $EDGE_POD (on VM2)"
echo " Edge URL : $EDGE_URL"
echo " VM2 IF   : $VM2_IFACE"

apply_tc() {
  local DELAY=$1 LOSS=$2
  ssh chanudi@$VM2_IP \
    "sudo tc qdisc replace dev $VM2_IFACE root netem delay ${DELAY}ms loss ${LOSS}%"
}

reset_tc() {
  ssh chanudi@$VM2_IP \
    "sudo tc qdisc del dev $VM2_IFACE root 2>/dev/null || true"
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
    sleep 3

    OUTFILE="$RESULTS_DIR/scenario_${SCENARIO}_delay${DELAY}ms_loss${LOSS}pct.json"

    k6 run -e TARGET_URL=$EDGE_URL \
           --out json=$OUTFILE \
           experiments/load_test.js

    echo " Saved -> $OUTFILE"
    SCENARIO=$((SCENARIO + 1))
    sleep 5

  done
done

reset_tc
echo ""
echo "All 12 edge end-to-end scenarios complete. Network reset."
