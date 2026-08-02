# Environment Setup

Complete setup guide for the two-VM KubeEdge experimental environment used in this research.

## Architecture Overview

```
VM1 (Cloud Node — 192.168.1.123)          VM2 (Edge Node — 192.168.1.144)
┌─────────────────────────────────┐        ┌──────────────────────────────┐
│  Minikube v1.35.1 (docker)      │        │  containerd v1.6.x           │
│  Kubernetes v1.26.0             │◄──────►│  KubeEdge EdgeCore v1.17.0   │
│  KubeEdge CloudCore v1.17.0     │        │  Ubuntu 22.04 LTS            │
│  Istio v1.20 (minimal)          │        │  Pod subnet: 10.244.2.0/24   │
│  Prometheus + Grafana           │        └──────────────────────────────┘
│  k6 v1.7.1                      │
│  Pod subnet: 10.244.0.0/24      │
└─────────────────────────────────┘
```

---

## VM Specifications

| Component | VM1 (Cloud) | VM2 (Edge) |
|-----------|-------------|------------|
| OS | Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |
| IP Address | 192.168.1.123 | 192.168.1.144 |
| vCPU | 4 | 2 |
| RAM | 6 GB | 2 GB |
| Disk | 40 GB | 20 GB |
| Network | VirtualBox Bridged | VirtualBox Bridged |
| Container runtime | Docker (Minikube internal) | containerd |

---

## VM1 Setup — Cloud Node

### 1. System Prerequisites

```bash
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y curl wget apt-transport-https ca-certificates \
  gnupg lsb-release software-properties-common net-tools iputils-ping iproute2

# Disable swap — required for Kubernetes
sudo swapoff -a
sudo sed -i '/ swap / s/^\(.*\)$/#\1/' /etc/fstab
```

### 2. Install Docker

```bash
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
  sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo "deb [arch=$(dpkg --print-architecture) \
  signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin
sudo usermod -aG docker $USER && newgrp docker
```

### 3. Install Minikube and kubectl

```bash
curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
sudo install minikube-linux-amd64 /usr/local/bin/minikube

curl -LO "https://dl.k8s.io/release/$(curl -L -s \
  https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl

minikube start --driver=docker --cpus=4 --memory=6144 \
  --kubernetes-version=v1.26.0
minikube status
```

### 4. Install KubeEdge CloudCore

```bash
wget https://github.com/kubeedge/kubeedge/releases/download/v1.17.0/keadm-v1.17.0-linux-amd64.tar.gz
tar -zxvf keadm-v1.17.0-linux-amd64.tar.gz
sudo cp keadm-v1.17.0-linux-amd64/keadm/keadm /usr/local/bin/
sudo chmod +x /usr/local/bin/keadm

# Replace with your actual VM1 IP
sudo keadm init \
  --advertise-address=192.168.1.123 \
  --kubeedge-version=1.17.0 \
  --kube-config=$HOME/.kube/config

sudo systemctl status cloudcore

# Generate join token for VM2 — SAVE THIS OUTPUT
keadm gettoken --kube-config=$HOME/.kube/config
```

### 5. Flannel CNI — Route to Edge Pod Subnet

KubeEdge edge nodes cannot run Flannel DaemonSets. Add static routes manually:

```bash
MINIKUBE_IP=$(minikube ip)

# VM1 host routes
sudo ip route add 10.244.2.0/24 via 192.168.1.144
sudo ip route add 10.244.0.0/24 via $MINIKUBE_IP

# iptables FORWARD rules
BRIDGE=$(ip link show | grep br- | awk '{print $2}' | tr -d ':' | head -1)
sudo iptables -I FORWARD 1 -i $BRIDGE -o enp0s3 -j ACCEPT
sudo iptables -I FORWARD 1 -i enp0s3 -o $BRIDGE -j ACCEPT

# MASQUERADE — only for non-pod-subnet traffic
sudo iptables -t nat -A POSTROUTING \
  -s 10.244.0.0/16 ! -d 10.244.0.0/16 -o enp0s3 -j MASQUERADE

# Route inside minikube
minikube ssh -- sudo ip route add 10.244.2.0/24 via 192.168.49.1
```

### 6. Persist Routes on Reboot

```bash
sudo tee /etc/systemd/system/kubeedge-routes.service << 'EOF'
[Unit]
Description=KubeEdge pod subnet routes
After=network.target docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/bash -c '\
  sysctl -w net.ipv4.ip_forward=1 ; \
  ip route add 10.244.2.0/24 via 192.168.1.144 2>/dev/null || true ; \
  ip route add 10.244.0.0/24 via $(minikube ip) 2>/dev/null || true ; \
  iptables -I FORWARD 1 -i br-034758535fea -o enp0s3 -j ACCEPT 2>/dev/null || true ; \
  iptables -I FORWARD 1 -i enp0s3 -o br-034758535fea -j ACCEPT 2>/dev/null || true ; \
  iptables -t nat -A POSTROUTING -s 10.244.0.0/16 ! -d 10.244.0.0/16 -o enp0s3 -j MASQUERADE 2>/dev/null || true'

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable kubeedge-routes.service
sudo systemctl start kubeedge-routes.service
```

### 7. Install Istio

```bash
curl -L https://istio.io/downloadIstio | ISTIO_VERSION=1.20.0 sh -
echo 'export PATH=$HOME/istio-1.20.0/bin:$PATH' >> ~/.bashrc
source ~/.bashrc

istioctl install --set profile=minimal -y
kubectl get pods -n istio-system --watch   # wait for Running

# Enable injection on cloud-tier only
kubectl label namespace cloud-tier istio-injection=enabled
```

### 8. Install Prometheus + Grafana + k6

```bash
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace

# Install k6
sudo gpg --no-default-keyring \
  --keyring /usr/share/keyrings/k6-archive-keyring.gpg \
  --keyserver hkp://keyserver.ubuntu.com:80 \
  --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
echo 'deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] \
  https://dl.k6.io/deb stable main' | \
  sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update && sudo apt-get install -y k6
```

---

## VM2 Setup — Edge Node

### 1. System Prerequisites

```bash
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y curl wget apt-transport-https ca-certificates \
  gnupg lsb-release net-tools iputils-ping iproute2
sudo swapoff -a
sudo sed -i '/ swap / s/^\(.*\)$/#\1/' /etc/fstab
```

### 2. Install Docker

Same steps as VM1 Section 2.

### 3. Install KubeEdge EdgeCore

```bash
wget https://github.com/kubeedge/kubeedge/releases/download/v1.17.0/keadm-v1.17.0-linux-amd64.tar.gz
tar -zxvf keadm-v1.17.0-linux-amd64.tar.gz
sudo cp keadm-v1.17.0-linux-amd64/keadm/keadm /usr/local/bin/
sudo chmod +x /usr/local/bin/keadm

# Replace with your VM1 IP and token from keadm gettoken
sudo keadm join \
  --cloudcore-ipport=192.168.1.123:10000 \
  --token=<TOKEN_FROM_VM1> \
  --kubeedge-version=1.17.0 \
  --edgenode-name=edge-node-vm2

sudo systemctl status edgecore
```

### 4. Flannel Subnet Configuration

KubeEdge edge nodes need manual Flannel configuration:

```bash
sudo mkdir -p /run/flannel

sudo tee /run/flannel/subnet.env << 'EOF'
FLANNEL_NETWORK=10.244.0.0/16
FLANNEL_SUBNET=10.244.2.1/24
FLANNEL_MTU=1450
FLANNEL_IPMASQ=true
EOF

# Persist across reboots
sudo tee /etc/systemd/system/flannel-subnet.service << 'EOF'
[Unit]
Description=Flannel subnet env for KubeEdge edge node
After=network.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/bash -c '\
  mkdir -p /run/flannel && \
  echo "FLANNEL_NETWORK=10.244.0.0/16" > /run/flannel/subnet.env && \
  echo "FLANNEL_SUBNET=10.244.2.1/24" >> /run/flannel/subnet.env && \
  echo "FLANNEL_MTU=1450" >> /run/flannel/subnet.env && \
  echo "FLANNEL_IPMASQ=true" >> /run/flannel/subnet.env'

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable flannel-subnet.service
sudo systemctl start flannel-subnet.service

# Add route to cloud pod subnet
sudo ip route add 10.244.0.0/16 via 192.168.1.123
echo "ip route add 10.244.0.0/16 via 192.168.1.123 2>/dev/null || true" | \
  sudo tee -a /etc/rc.local
```

### 5. socat Port Forwarding Service

KubeEdge edge nodes do not run kube-proxy. A dynamic socat service forwards
traffic from VM2 host port 5678 to the edge pod:

```bash
sudo tee /usr/local/bin/edge-echo-forward.sh << 'EOF'
#!/bin/bash
# Dynamic socat forwarding — detects current edge pod IP via crictl
while true; do
  POD_IP=$(crictl --runtime-endpoint unix:///run/containerd/containerd.sock \
    ps --name edge-echo -o json 2>/dev/null | \
    python3 -c "import json,sys; \
      cs=json.load(sys.stdin)['containers']; \
      print(cs[0]['podSandboxId'][:8] if cs else '')" 2>/dev/null)

  if [ -n "$POD_IP" ]; then
    SANDBOX_IP=$(crictl --runtime-endpoint \
      unix:///run/containerd/containerd.sock \
      inspectp $POD_IP 2>/dev/null | \
      python3 -c "import json,sys; \
        d=json.load(sys.stdin); \
        print(d['status']['network']['ip'])" 2>/dev/null)

    if [ -n "$SANDBOX_IP" ]; then
      socat TCP-LISTEN:5678,reuseaddr,fork TCP:${SANDBOX_IP}:5678 &
      SOCAT_PID=$!
      wait $SOCAT_PID
    fi
  fi
  sleep 5
done
EOF

sudo chmod +x /usr/local/bin/edge-echo-forward.sh

sudo tee /etc/systemd/system/edge-echo-forward.service << 'EOF'
[Unit]
Description=socat port forward for edge-echo pod
After=edgecore.service
Requires=edgecore.service

[Service]
ExecStart=/usr/local/bin/edge-echo-forward.sh
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable edge-echo-forward.service
sudo systemctl start edge-echo-forward.service
```

---

## Namespace and Node Labels (VM1)

```bash
kubectl create namespace edge-tier
kubectl create namespace cloud-tier

kubectl label node minikube tier=cloud
kubectl label node edge-node-vm2 tier=edge

# Verify
kubectl get nodes --show-labels | grep tier
```

---

## Verify Complete Setup

```bash
# Both nodes Ready
kubectl get nodes

# Edge pod on VM2, cloud pod on VM1
kubectl get pods -n edge-tier -o wide
kubectl get pods -n cloud-tier -o wide

# Direct access
curl http://192.168.1.144:5678    # hello from edge (VM2)
curl http://$(minikube ip):5678   # hello from cloud (VM1)

# Istio ingress
MINIKUBE_IP=$(minikube ip)
INGRESS_PORT=$(kubectl get svc istio-ingressgateway -n istio-system \
  -o jsonpath='{.spec.ports[?(@.port==80)].nodePort}')
curl -H 'Host: edge.research.local' http://$MINIKUBE_IP:$INGRESS_PORT
curl -H 'Host: cloud.research.local' http://$MINIKUBE_IP:$INGRESS_PORT
```
