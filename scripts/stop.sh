#!/usr/bin/env bash
set -euo pipefail
echo "Arrêt des conteneurs (volumes conservés)..."
docker-compose --profile monitoring --profile tracing down
