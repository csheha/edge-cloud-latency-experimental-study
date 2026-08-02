### 5.1 Create the Namespaces
    # Create edge-tier namespace (workloads will run on VM2 / edge-node-vm2)
    kubectl create namespace edge-tier
    
    # Create cloud-tier namespace (workloads will run on VM1 / minikube node)
    kubectl create namespace cloud-tier
    
    # Verify
    kubectl get namespaces | grep -E 'edge-tier|cloud-tier'


### 5.2 Label the Nodes for Workload Scheduling
    Kubernetes uses node labels to decide where to schedule pods. You add labels so that edge pods go to VM2 and cloud pods stay on VM1.

    # Label VM1 (minikube node) as the cloud node
    kubectl label node minikube tier=cloud
    
    # Label VM2 (edge-node-vm2) as the edge node
    kubectl label node edge-node-vm2 tier=edge
    
    # Verify labels
    kubectl get nodes --show-labels | grep tier
    # minikube       ... tier=cloud
    # edge-node-vm2  ... tier=edge