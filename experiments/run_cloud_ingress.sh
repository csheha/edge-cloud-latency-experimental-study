#!/bin/bash
# experiments/run_cloud_ingress.sh
# Measures INGRESS latency: k6 -> Istio IngressGateway -> cloud-echo (VM1)
# tc delay applied on cloud pod eth0 via kubectl exec
# Ingress URL uses minikube IP (same as run_cloud_e2e.sh — confirmed working)

set -e

MINIKUBE_IP=$(minikube ip)
INGRESS_PORT=$(kubectl get svc istio-ingressgateway -n istio-system \
  -o jsonpath='{.spec.ports[?(@.port==80)].nodePort}')
INGRESS_URL="http://${MINIKUBE_IP}:${INGRESS_PORT}"

CLOUD_POD=$(kubectl get pod -n cloud-tier -l app=cloud-echo \
  -o jsonpath='{.items[0].metadata.name}')

RESULTS_DIR="./results_cloud_ingress"
mkdir -p $RESULTS_DIR

echo "=================================================="
echo " Cloud Ingress Latency — 12 Scenarios"
echo "=================================================="
echo " Cloud Pod  : $CLOUD_POD (on VM1)"
echo " Ingress URL: $INGRESS_URL"
echo " Host Header: cloud.research.local"

# Sanity check
echo "Testing ingress routing..."
curl -s --max-time 5 -H 'Host: cloud.research.local' \
  $INGRESS_URL | grep -q 'hello' && \
  echo "Ingress routing OK" || \
  { echo "ERROR: Ingress not routing to cloud pod"; exit 1; }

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

    k6 run -e TARGET_URL=$INGRESS_URL \
           -e HOST_HEADER='cloud.research.local' \
           --out json=$OUTFILE \
           experiments/load_test.js

    echo " Saved -> $OUTFILE"
    SCENARIO=$((SCENARIO + 1))
    sleep 5

  done
done

# Reset tc
kubectl exec -n cloud-tier $CLOUD_POD -c netem-sidecar -- \
  tc qdisc del dev eth0 root 2>/dev/null || true

echo ""
echo "All 12 cloud ingress scenarios complete."
