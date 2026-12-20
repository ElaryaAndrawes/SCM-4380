$ErrorActionPreference = "Stop"

$docker = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe"

Write-Host "Resetting SCM-4380 Training Management System..."

# Stop both services
& $docker stop service-a service-b

if ($LASTEXITCODE -ne 0) {
    throw "Failed to stop containers"
}

# Start Service B first
& $docker start service-b

if ($LASTEXITCODE -ne 0) {
    throw "Failed to start Service B"
}

Start-Sleep -Seconds 3

# Start Service A
& $docker start service-a

if ($LASTEXITCODE -ne 0) {
    throw "Failed to start Service A"
}

Write-Host "Reset completed successfully"
Write-Host "Initial capacities:"
Write-Host "4380-R1: 4400"
Write-Host "4380-R2: 4405"
Write-Host "4380-R3: 4410"