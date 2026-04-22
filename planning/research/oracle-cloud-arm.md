# Oracle Cloud Always Free ARM VM

## Specs (VM.Standard.A1.Flex)
- 4 OCPUs total (flexible allocation across up to 4 instances)
- 24 GB RAM total
- 200 GB block storage total (boot + block combined)
- 10 TB outbound bandwidth/month
- 20 GB object storage
- Ubuntu or Oracle Linux (ARM/aarch64)

## Provisioning Steps
1. Create account → set home region (cannot change later)
2. VCN: Networking → Virtual Cloud Networks → Start VCN Wizard → "Create VCN with Internet Connectivity"
3. Compute → Instances → Create Instance
4. Shape: Change → Ampere → VM.Standard.A1.Flex → 4 OCPUs, 24 GB RAM
5. Image: Ubuntu (recommended) — select aarch64 variant
6. Networking: public subnet, enable public IPv4
7. SSH key: upload `~/.ssh/id_rsa.pub` or generate new pair (download immediately)
8. Create — retry if "Out of host capacity" (very common)

## Open Ports (Security List + OS Firewall)
```bash
# Ubuntu iptables
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 8000 -j ACCEPT
sudo netfilter-persistent save
```
Also add ingress rules in OCI Console → VCN → Security Lists for ports 22, 80, 443, 8000.

## Docker Install (Ubuntu ARM)
```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
echo "deb [arch=arm64 signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt-get update && sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo usermod -aG docker $USER
```
Docker Compose v2 included as `docker compose` plugin.

## Idle Reclamation Prevention
Oracle reclaims if CPU/network/memory all below 20% for 7 days.

**Best option:** Upgrade to Pay-As-You-Go (PAYG) — no charges within Always Free limits, reclamation disabled.

**Keepalive cron (if staying free-only):**
```bash
# /home/ubuntu/keepalive.sh
#!/bin/bash
for i in $(seq 1 $(nproc)); do while : ; do : ; done & done
sleep 60
kill $(jobs -p)
```
```
*/5 * * * * /home/ubuntu/keepalive.sh
```

## Daily Backup (pg_dump → Object Storage)
```bash
# /home/ubuntu/backup.sh
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
pg_dump -U postgres mydb | gzip > /tmp/mydb_${TIMESTAMP}.sql.gz
oci os object put --bucket-name my-backups --file /tmp/mydb_${TIMESTAMP}.sql.gz \
  --name "db-backups/mydb_${TIMESTAMP}.sql.gz" --no-multipart
rm /tmp/mydb_${TIMESTAMP}.sql.gz
```
```
0 2 * * * /home/ubuntu/backup.sh
```
Prerequisites: `oci setup config`, create Object Storage bucket.

## ARM Gotchas
- Use `arm64`/`aarch64` Docker image variants — most official images support multi-arch
- No x86 emulation — x86-only images won't run
- Some pip packages with C extensions need `build-essential` / `gcc`
- Playwright/Chromium: use official ARM builds
- "Out of capacity" errors are very common — retry or try different availability domain
