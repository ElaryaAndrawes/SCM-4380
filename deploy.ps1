$ErrorActionPreference = "Stop"
$dockerBin = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin"

$env:Path = "$dockerBin;$env:Path"

# ==========================================
# SCM-4380 CI/CD Automation
# ==========================================

$docker = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe"
$kubectl = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\kubectl.exe"
$python = ".\.venv\Scripts\python.exe"

$namespace = "scm-4380"
$nodeName = "desktop-control-plane"
$debugPod = "scm-4380-image-loader"

$images = @(
    "scm-4380-service-a:1.0",
    "scm-4380-service-b:1.0"
)

$failed = $false

Start-Transcript -Path "pipeline.log" -Force

try {

    # ======================================
    # Step 1: Git Verification
    # ======================================

    Write-Host "Step 1: Checking Git commit"

    git rev-parse --verify HEAD

    if ($LASTEXITCODE -ne 0) {
        throw "Git verification failed"
    }


    # ======================================
    # Step 2: Python Syntax
    # ======================================

    Write-Host "Step 2: Checking Python syntax"

    & $python -m compileall -q service_a service_b

    if ($LASTEXITCODE -ne 0) {
        throw "Python syntax check failed"
    }


    # ======================================
    # Step 3: Automated Tests
    # ======================================

    Write-Host "Step 3: Running pytest"

    & $python -m pytest tests -v

    if ($LASTEXITCODE -ne 0) {
        throw "Automated tests failed"
    }


    # ======================================
    # Step 4: Docker Build
    # ======================================

    Write-Host "Step 4: Building Service A"

    & $docker build `
        -t scm-4380-service-a:1.0 `
        -f service_a/Dockerfile .

    if ($LASTEXITCODE -ne 0) {
        throw "Service A Docker build failed"
    }

    Write-Host "Building Service B"

    & $docker build `
        -t scm-4380-service-b:1.0 `
        -f service_b/Dockerfile .

    if ($LASTEXITCODE -ne 0) {
        throw "Service B Docker build failed"
    }


    # ======================================
    # Step 5: Kubernetes Preparation
    # ======================================

    Write-Host "Step 5: Checking Kubernetes node"

    & $kubectl get node $nodeName

    if ($LASTEXITCODE -ne 0) {
        throw "Kubernetes node unavailable"
    }

    & $kubectl apply -f k8s/namespace.yaml

    if ($LASTEXITCODE -ne 0) {
        throw "Namespace creation failed"
    }


    # ======================================
    # Step 6: Create Image Loader
    # ======================================

    Write-Host "Step 6: Preparing image loader"

    $loaderYaml = @"
apiVersion: v1
kind: Pod
metadata:
  name: $debugPod
  namespace: default
spec:
  nodeName: $nodeName
  restartPolicy: Never
  containers:
    - name: loader
      image: busybox
      command: ["sleep", "3600"]
      securityContext:
        privileged: true
      volumeMounts:
        - name: host-root
          mountPath: /host
  volumes:
    - name: host-root
      hostPath:
        path: /
        type: Directory
"@

    # Remove a previous temporary loader if present
    & $kubectl delete pod $debugPod `
        -n default `
        --ignore-not-found=true `
        --wait=true

    if ($LASTEXITCODE -ne 0) {
        throw "Failed to clean up previous image loader"
    }

    $loaderYaml | & $kubectl apply -f -

    if ($LASTEXITCODE -ne 0) {
        throw "Image loader creation failed"
    }

    & $kubectl wait `
        --for=condition=Ready `
        pod/$debugPod `
        -n default `
        --timeout=120s

    if ($LASTEXITCODE -ne 0) {
        throw "Image loader not ready"
    }


    # ======================================
    # Step 7: Import Docker Images
    # ======================================

    Write-Host "Step 7: Importing Docker images"

    foreach ($image in $images) {

        $tarFile = $image.Replace(":", "-") + ".tar"
        $remoteFile = "/tmp/$tarFile"

        Write-Host "Exporting $image"

        & $docker save -o $tarFile $image

        if ($LASTEXITCODE -ne 0) {
            throw "Docker export failed: $image"
        }

        Write-Host "Copying image to loader"

        & $kubectl cp `
            $tarFile `
            "default/${debugPod}:${remoteFile}"

        if ($LASTEXITCODE -ne 0) {
            throw "Image copy failed: $image"
        }

        Write-Host "Copying image to Kubernetes node"

        & $kubectl exec -n default $debugPod -- `
            cp $remoteFile "/host/tmp/$tarFile"

        if ($LASTEXITCODE -ne 0) {
            throw "Node image copy failed: $image"
        }

        Write-Host "Importing image into containerd"

        & $kubectl exec -n default $debugPod -- `
            chroot /host /usr/local/bin/ctr `
            -n k8s.io images import "/tmp/$tarFile"

        if ($LASTEXITCODE -ne 0) {
            throw "Containerd import failed: $image"
        }

        Write-Host "Image imported: $image"

        # Remove temporary image archives
        & $kubectl exec -n default $debugPod -- `
            rm -f $remoteFile "/host/tmp/$tarFile"

        if ($LASTEXITCODE -ne 0) {
            throw "Temporary image cleanup failed: $image"
        }

        Remove-Item -LiteralPath $tarFile -Force
    }


    # ======================================
    # Step 8: Kubernetes Deployment
    # ======================================

    Write-Host "Step 8: Deploying Kubernetes services"

    & $kubectl apply -f k8s/service-b.yaml

    if ($LASTEXITCODE -ne 0) {
        throw "Service B deployment failed"
    }

    & $kubectl apply -f k8s/service-a.yaml

    if ($LASTEXITCODE -ne 0) {
        throw "Service A deployment failed"
    }


    # ======================================
    # Step 9: Verify Rollouts
    # ======================================

    Write-Host "Restarting Kubernetes deployments"

    & $kubectl rollout restart deployment/service-b -n $namespace
    if ($LASTEXITCODE -ne 0) {
        throw "Service B restart failed"
    }

    & $kubectl rollout restart deployment/service-a -n $namespace
    if ($LASTEXITCODE -ne 0) {
        throw "Service A restart failed"
    }

    Write-Host "Step 9: Verifying deployments"

    & $kubectl rollout status `
        deployment/service-b `
        -n $namespace `
        --timeout=120s

    if ($LASTEXITCODE -ne 0) {
        throw "Service B rollout failed"
    }

    & $kubectl rollout status `
        deployment/service-a `
        -n $namespace `
        --timeout=120s

    if ($LASTEXITCODE -ne 0) {
        throw "Service A rollout failed"
    }


    # ======================================
    # Step 10: Final Status
    # ======================================

    Write-Host "Step 10: Kubernetes status"

    & $kubectl get pods -n $namespace

    if ($LASTEXITCODE -ne 0) {
        throw "Failed to retrieve Kubernetes pod status"
    }

    Write-Host "PIPELINE COMPLETED SUCCESSFULLY"

}
catch {

    $failed = $true

    Write-Host "PIPELINE FAILED: $_"

}
finally {

    # Remove the temporary privileged loader
    if (Test-Path $kubectl) {
        & $kubectl delete pod $debugPod `
            -n default `
            --ignore-not-found=true `
            --wait=false
    }

    Stop-Transcript
}

if ($failed) {
    exit 1
}