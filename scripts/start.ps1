param(
    [switch]$Monitoring,
    [switch]$Tracing,
    [switch]$Build
)

$profiles = @()
if ($Monitoring) { $profiles += "--profile"; $profiles += "monitoring" }
if ($Tracing) { $profiles += "--profile"; $profiles += "tracing" }

$argsList = @() + $profiles + @("up", "-d")
if ($Build) { $argsList += "--build" }

Write-Host "Démarrage du CRM Cloud Native..." -ForegroundColor Cyan
& docker-compose @argsList
if ($LASTEXITCODE -eq 0) {
    docker-compose ps
}
