$confirm = Read-Host "ATTENTION : Cette commande supprime TOUTES les données de développement (volumes PostgreSQL/Redis). Tapez 'OUI' pour confirmer"
if ($confirm -ne "OUI") {
    Write-Host "Opération annulée." -ForegroundColor Green
    exit 0
}

Write-Host "Réinitialisation complète de l'environnement de développement..." -ForegroundColor Red
docker-compose --profile monitoring --profile tracing down -v
docker-compose up -d --build
