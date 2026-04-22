# Task: Oracle Cloud Account Setup + ARM VM Provisioning

## Description
Provision an Oracle Cloud ARM-based VM (VM.Standard.A1.Flex) in ap-mumbai-1 with Ubuntu 22.04 aarch64, configure networking (VCN, subnet, security lists), and install Docker + Docker Compose on the instance. This is the foundational infrastructure for the entire Medicine Price Comparison Engine.

## Background
The project requires a cost-effective ARM server to run all services. Oracle Cloud's Always Free tier provides up to 4 OCPUs and 24 GB RAM on Ampere A1 instances, making it ideal for this workload. The VM must be provisioned with proper networking (open ports 80, 443, 22) and have Docker installed before any application containers can run. All subsequent tasks depend on this VM being available and SSH-accessible.

## Technical Requirements
1. Create an Oracle Cloud account with ap-mumbai-1 (Mumbai) as the home region
2. Create a VCN (Virtual Cloud Network) with a public subnet
3. Configure security list ingress rules: TCP 22 (SSH), TCP 80 (HTTP), TCP 443 (HTTPS)
4. Configure security list egress rule: allow all outbound traffic
5. Provision a VM.Standard.A1.Flex instance: 4 OCPU, 24 GB RAM, Ubuntu 22.04 aarch64
6. Attach a boot volume of at least 100 GB
7. Generate and attach an SSH key pair for access
8. Install Docker Engine (arm64) and Docker Compose plugin on the VM
9. Create a non-root user `deploy` with Docker group membership
10. Configure UFW firewall: allow 22, 80, 443

## Dependencies
- None (this is the first task)

## Implementation Approach

### 1. OCI Console — Networking Setup

Create VCN via OCI Console or CLI:
- VCN CIDR: `10.0.0.0/16`
- Public subnet CIDR: `10.0.0.0/24`
- Internet Gateway attached to VCN
- Route table: `0.0.0.0/0` → Internet Gateway

Security list ingress rules:
```
Source: 0.0.0.0/0, Protocol: TCP, Dest Port: 22   (SSH)
Source: 0.0.0.0/0, Protocol: TCP, Dest Port: 80   (HTTP)
Source: 0.0.0.0/0, Protocol: TCP, Dest Port: 443  (HTTPS)
```

### 2. OCI Console — VM Provisioning

- Shape: `VM.Standard.A1.Flex`
- OCPUs: 4, Memory: 24 GB
- Image: Canonical Ubuntu 22.04 aarch64
- Boot volume: 100 GB
- Subnet: the public subnet created above
- Assign public IPv4 address
- Upload SSH public key

### 3. SSH Key Generation (local machine)

```bash
ssh-keygen -t ed25519 -f ~/.ssh/medicine-engine-oci -C "medicine-engine-deploy"
```

### 4. Post-Provision Server Setup Script

Create file: `medicine-engine/infra/setup-vm.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail

# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install Docker
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Create deploy user
sudo useradd -m -s /bin/bash -G docker deploy
sudo mkdir -p /home/deploy/.ssh
sudo cp ~/.ssh/authorized_keys /home/deploy/.ssh/
sudo chown -R deploy:deploy /home/deploy/.ssh
sudo chmod 700 /home/deploy/.ssh
sudo chmod 600 /home/deploy/.ssh/authorized_keys

# Configure firewall
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable

# Verify Docker
docker --version
docker compose version
```

### 5. SSH Config (local machine)

Add to `~/.ssh/config`:
```
Host medicine-engine
    HostName <VM_PUBLIC_IP>
    User deploy
    IdentityFile ~/.ssh/medicine-engine-oci
    StrictHostKeyChecking accept-new
```

## Acceptance Criteria

### Scenario: VM is accessible via SSH
**Given** the VM is provisioned and the SSH key is configured
**When** running `ssh medicine-engine "uname -a"`
**Then** the output contains `aarch64` and `Ubuntu`

### Scenario: Docker is installed and functional
**Given** SSH access to the VM as the `deploy` user
**When** running `ssh medicine-engine "docker run --rm hello-world"`
**Then** the output contains "Hello from Docker!"

### Scenario: Docker Compose plugin is available
**Given** SSH access to the VM
**When** running `ssh medicine-engine "docker compose version"`
**Then** the output shows Docker Compose v2.x

### Scenario: Required ports are open
**Given** the VM is running with UFW enabled
**When** running `ssh medicine-engine "sudo ufw status"`
**Then** ports 22, 80, and 443 are listed as ALLOW

## Metadata
- **Complexity**: Medium
- **Labels**: infrastructure, oracle-cloud, provisioning, step-01
- **Required Skills**: Oracle Cloud Console, Linux administration, Docker installation, networking
