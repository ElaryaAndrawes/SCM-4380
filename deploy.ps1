$ErrorActionPreference = "Stop"

$docker = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe"
$kubectl = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\kubectl.exe"
$python = ".\.venv\Scripts\python.exe"

Start-Transcript -Path "pipeline.log" -Force

try {
    Write-Host "Step 1: Checking Git commit"

    git rev-parse --verify HEAD

    if ($LASTEXITCODE -ne 0) {
        throw "Git commit check failed"
    }

    Write-Host "Step 2: Running Python checks"

    & $python -m compileall -q service_a service_b

    if ($LASTEXITCODE -ne 0) {
        throw "Python checks failed"
    }

    Write-Host "Step 3: Running automated tests"

    & $python -m pytest tests -v

    if ($LASTEXITCODE -ne 0) {
        throw "Automated tests failed"
    }

    Write-Host "Step 4: Building Docker images"

    & $docker build -t scm-4380-service-a:1.0 -f service_a/Dockerfile .

    if ($LASTEXITCODE -ne 0) {
        throw "Service A build failed"
    }

    & $docker build -t scm-4380-service-b:1.0 -f service_b/Dockerfile .

    if ($LASTEXITCODE -ne 0) {
        throw "Service B build failed"
    }

    Write-Host "Step 5: Deploying Kubernetes manifests"

    & $kubectl apply -f k8s/namespace.yaml

    if ($LASTEXITCODE -ne 0) {
        throw "Namespace deployment failed"
    }

    & $kubectl apply -f k8s/service-b.yaml

    if ($LASTEXITCODE -ne 0) {
        throw "Service B deployment failed"
    }

    & $kubectl apply -f k8s/service-a.yaml

    if ($LASTEXITCODE -ne 0) {
        throw "Service A deployment failed"
    }

    Write-Host "Step 6: Verifying Kubernetes deployment"

    & $kubectl rollout status deployment/service-b -n scm-4380 --timeout=60s

    if ($LASTEXITCODE -ne 0) {
        throw "Service B deployment failed"
    }

    & $kubectl rollout status deployment/service-a -n scm-4380 --timeout=60s

    if ($LASTEXITCODE -ne 0) {
        throw "Service A deployment failed"
    }

    Write-Host "Pipeline commands completed successfully"
}
catch {
    Write-Host "PIPELINE FAILED: $_"
    exit 1
}
finally {
    Stop-Transcript
}