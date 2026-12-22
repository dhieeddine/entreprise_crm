$services = @(
    @{ Name = "Auth Service"; Url = "http://localhost:8001/ready" },
    @{ Name = "Customer Service"; Url = "http://localhost:8002/ready" },
    @{ Name = "Sales Service"; Url = "http://localhost:8003/ready" },
    @{ Name = "Notification Service"; Url = "http://localhost:8004/ready" },
    @{ Name = "Frontend"; Url = "http://localhost:3000" }
)

$allOk = $true
foreach ($svc in $services) {
    try {
        $resp = Invoke-WebRequest -Uri $svc.Url -UseBasicParsing -TimeoutSec 5
        Write-Host "[OK] $($svc.Name) ($($svc.Url)) -> HTTP $($resp.StatusCode)" -ForegroundColor Green
    } catch {
        Write-Host "[KO] $($svc.Name) ($($svc.Url)) -> $($_.Exception.Message)" -ForegroundColor Red
        $allOk = $false
    }
}

if (-not $allOk) { exit 1 }
