#!/usr/bin/env bash
set -euo pipefail
echo "Démarrage du CRM Cloud Native..."
docker-compose "$@" up -d --build
docker-compose ps
