#!/bin/bash
# Reconnect to a rented GPU running serve_gemma_sft.sh and (re)open ViSQL on port 8770.
#   bash scripts/mo_visql.sh IP PORT
set -e
cd "$(dirname "$0")/.."
[ $# -eq 2 ] || { echo "usage: bash scripts/mo_visql.sh IP PORT"; exit 1; }
pkill -f "18000:127.0.0.1:8000" || true
pkill -f "demo --port 8770" || true
sleep 1
ssh -f -N -i ~/.ssh/vast_ed25519 -p "$2" -L 18000:127.0.0.1:8000 \
  -o IdentitiesOnly=yes -o ExitOnForwardFailure=yes -o ConnectTimeout=15 \
  -o ServerAliveInterval=15 -o StrictHostKeyChecking=accept-new \
  -o UserKnownHostsFile=~/.ssh/known_hosts_vast "root@$1" > /dev/null 2>&1
curl -sf -m 15 http://127.0.0.1:18000/v1/models | grep -q gemma-sft || { echo "Mô hình chưa sẵn sàng"; exit 1; }
VISQL_MODEL_URL=http://127.0.0.1:18000/v1 VISQL_MODEL=gemma-sft \
  VISQL_MODEL_LABEL="Gemma 4 E4B (SFT)" VISQL_MODEL_API_KEY=none \
  nohup .venv/bin/python -m demo --port 8770 > /tmp/visql.log 2>&1 < /dev/null &
for _ in $(seq 20); do
  curl -sf -m 2 http://127.0.0.1:8770/api/config > /dev/null && { echo "ViSQL sẵn sàng: http://127.0.0.1:8770"; open http://127.0.0.1:8770; exit 0; }
  sleep 1
done
echo "ViSQL chưa mở được, xem /tmp/visql.log"; exit 1
