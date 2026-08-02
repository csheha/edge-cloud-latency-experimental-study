#!/bin/bash
# experiments/run_edge_ingress.sh
# Measures INGRESS latency: k6 -> Istio IngressGateway -> edge-echo (VM2)
# Uses Host header: edge.research.local for Istio routing
 
set -e
 
VM1_IP=$(minikube ip)
INGRESS_PORT=$(kubectl get svc istio-ingressgateway -n istio-system \
  -o jsonpath='{.spec.ports[?(@.port==80)].nodePort}')
INGRESS_URL="http://${VM1_IP}:${INGRESS_PORT}"
 
EDGE_POD=$(kubectl get pod -n edge-tier -l app=edge-echo \
  -o jsonpath='{.items[0].metadata.name}')
 
RESULTS_DIR="./results_edge_ingress"
mkdir -p $RESULTS_DIR
 
echo "=================================================="
echo " Edge Ingress Latency — 12 Scenarios"
echo " Ingress URL: $INGRESS_URL"
echo " Host Header: edge.research.local"
echo "=================================================="
 
# Sanity check
curl -s -H 'Host: edge.research.local' $INGRESS_URL | grep -q 'hello' && \
  echo 'Ingress routing OK' || { echo 'ERROR: Ingress not routing correctly'; exit 1; }
 
kubectl exec -n edge-tier $EDGE_POD -c netem-sidecar -- \
  tc qdisc del dev eth0 root 2>/dev/null || true
kubectl exec -n edge-tier $EDGE_POD -c netem-sidecar -- \
  tc qdisc add dev eth0 root netem delay 0ms
 
DELAYS=(10 50 100 200)
LOSSES=(0 5 10)
SCENARIO=1
 
for DELAY in "${DELAYS[@]}"; do
  for LOSS in "${LOSSES[@]}"; do
 
    echo "Scenario $SCENARIO | Delay=${DELAY}ms | Loss=${LOSS}%"
 
    kubectl exec -n edge-tier $EDGE_POD -c netem-sidecar -- \
      tc qdisc replace dev eth0 root netem delay ${DELAY}ms loss ${LOSS}%
 
    sleep 3
 
    OUTFILE="$RESULTS_DIR/scenario_${SCENARIO}.json"
 
    k6 run -e TARGET_URL=$INGRESS_URL \
           -e HOST_HEADER='edge.research.local' \
           --out json=$OUTFILE \
           experiments/load_test.js
 
    echo " Saved -> $OUTFILE"
    SCENARIO=$((SCENARIO + 1))
    sleep 5
 
  done
done
 
kubectl exec -n edge-tier $EDGE_POD -c netem-sidecar -- \
  tc qdisc del dev eth0 root
 
echo "All 12 edge ingress scenarios complete."
