#!/usr/bin/env bash
set -euo pipefail
for url in "http://localhost:8001/ready" "http://localhost:8002/ready" "http://localhost:8003/ready" "http://localhost:8004/ready" "http://localhost:3000"; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "$url" || true)
  echo "$url -> HTTP $code"
done
