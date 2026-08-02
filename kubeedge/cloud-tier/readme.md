kubectl apply -f kubernetes/cloud-echo-kubeedge.yaml
 
kubectl get pods -n cloud-tier --watch
# Target: 2/2 Running on minikube (VM1)
 
kubectl get pods -n cloud-tier -o wide
# NODE column must show: minikube
 
# Test the cloud service (use VM1 IP and NodePort 31002)
curl http://<VM1_IP>:31002
# Expected: hello from cloud (VM1)
 
# Also test from VM2 to confirm cross-VM connectivity works
# (SSH into VM2 and run:)
curl http://<VM1_IP>:31002
# Must succeed — this confirms VM2 can reach VM1's services