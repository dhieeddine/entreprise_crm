#!/usr/bin/env bash
set -euo pipefail
read -r -p "ATTENTION: Supprimer tous les volumes de dev ? (tapez OUI) : " confirm
if [[ "$confirm" != "OUI" ]]; then
  echo "Opération annulée."
  exit 0
fi
docker-compose --profile monitoring --profile tracing down -v
docker-compose up -d --build
