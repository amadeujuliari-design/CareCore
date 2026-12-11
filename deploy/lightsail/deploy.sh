#!/usr/bin/env bash
# Build e sobe API + Caddy neste diretório.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  echo "Falta .env — copie env.example e preencha com os secrets da Fly."
  exit 1
fi

chmod 600 .env || true

docker compose pull caddy || true
docker compose build --pull api
docker compose up -d

echo "Aguardando health..."
for i in $(seq 1 30); do
  if docker compose exec -T api python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/health', timeout=3)" 2>/dev/null; then
    echo "API healthy."
    docker compose ps
    exit 0
  fi
  sleep 2
done

echo "Health não respondeu a tempo. Logs:"
docker compose logs --tail=80 api
exit 1
