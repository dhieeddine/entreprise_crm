Write-Host "Arrêt des conteneurs du CRM (les volumes de données sont conservés)..." -ForegroundColor Yellow
docker-compose --profile monitoring --profile tracing down
