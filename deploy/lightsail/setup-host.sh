#!/usr/bin/env bash
# Bootstrap Ubuntu para CareCore+ API (Lightsail SP).
# Rodar como root ou com sudo na instância nova.
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Execute com sudo: sudo bash setup-host.sh"
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates curl git ufw fail2ban

# Docker (repositório oficial)
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
fi

systemctl enable --now docker

# Compose plugin
apt-get install -y --no-install-recommends docker-compose-plugin || true

# Firewall: SSH + HTTP/HTTPS (+ UDP 443 se usar HTTP/3 do Caddy)
# Restrinja SSH depois ao IP da operação no console Lightsail e no ufw
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 443/udp
ufw --force enable

mkdir -p /opt/carecore
echo "Host pronto. Clone o repo em /opt/carecore e configure deploy/lightsail/.env"
echo "Depois: cd /opt/carecore/deploy/lightsail && bash deploy.sh"
