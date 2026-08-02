#!/bin/bash
# experiments/run_cloud_p2p.sh
# Measures network latency: VM1 (cloud node) -> edge pod (VM2)
# Applies tc delay on VM1's own enp0s3 interface to simulate cloud-side
# network conditions — symmetric approach to run_edge_p2p.sh

set -e

VM2_IP="192.168.1.144"
VM1_IFACE="enp0s3"

EDGE_POD_IP=$(kubectl get pod -n edge-tier -l app=edge-echo \
  -o jsonpath='{.items[0].status.podIP}')

if [ -z "$EDGE_POD_IP" ]; then
  echo "ERROR: Edge pod IP empty"
  exit 1
fi

RESULTS_DIR="./results_cloud_p2p"
mkdir -p $RESULTS_DIR

echo "=================================================="
echo " Cloud Pod-to-Pod Ping — 12 Scenarios"
echo " FROM: VM1 host (cloud node)"
echo " TO:   $EDGE_POD_IP (edge pod on VM2)"
echo " tc applied on: VM1 enp0s3"
echo "=================================================="

# Verify connectivity
echo "Testing connectivity..."
if ! ping -c 2 -W 2 $EDGE_POD_IP > /dev/null 2>&1; then
  echo "ERROR: VM1 cannot reach edge pod at $EDGE_POD_IP"
  exit 1
fi
echo "Connectivity OK"

apply_tc() {
  local DELAY=$1 LOSS=$2
  sudo tc qdisc replace dev $VM1_IFACE root netem \
    delay ${DELAY}ms loss ${LOSS}%
}

reset_tc() {
  sudo tc qdisc del dev $VM1_IFACE root 2>/dev/null || true
}

reset_tc

DELAYS=(10 50 100 200)
LOSSES=(0 5 10)
SCENARIO=1

for DELAY in "${DELAYS[@]}"; do
  for LOSS in "${LOSSES[@]}"; do

    echo ""
    echo "Scenario $SCENARIO | ${DELAY}ms | ${LOSS}%"

    apply_tc $DELAY $LOSS
    sleep 2

    OUTFILE="$RESULTS_DIR/scenario_${SCENARIO}_delay${DELAY}_loss${LOSS}.txt"

    # Ping from VM1 host to edge pod — tc on enp0s3 affects this traffic
    ping -c 20 $EDGE_POD_IP > $OUTFILE 2>&1

    echo " Saved -> $OUTFILE"
    SCENARIO=$((SCENARIO + 1))
    sleep 3

  done
done

reset_tc
echo ""
echo "All 12 cloud pod-to-pod scenarios complete."