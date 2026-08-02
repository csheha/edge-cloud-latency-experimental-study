# Apply the deployment (run on VM1)
kubectl apply -f edge-tier/edge-echo-kubeedge.yaml
 
# Watch the pod — it will be scheduled on VM2 and may take 2–3 minutes
# because Docker must pull the images on VM2 over the internet
kubectl get pods -n edge-tier --watch
 
# Target state: 2/2 Running on edge-node-vm2
# NAME              READY   STATUS    NODE
# edge-echo-XXXX    2/2     Running   edge-node-vm2
 
# Verify which node the pod landed on
kubectl get pods -n edge-tier -o wide
# NODE column must show: edge-node-vm2
 
# Test the service from VM1 (using VM2 IP and NodePort 31001)
curl http://<VM2_IP>:31001
# Expected: hello from edge (VM2)

