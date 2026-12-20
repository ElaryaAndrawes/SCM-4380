# SCM-4380: Training Management System

## Assignment Information

- Course: Software Configuration Management
- Instructor: Dr. Youssef Senousy
- Assignment Number: 4380
- Project: Training Management System
- Namespace: scm-4380
- Type: Individual Assignment

## Project Description

A distributed Training Management System consisting of two independently runnable microservices.

### Service A: Enrolment Service

Responsible for managing course enrolments.

Features:
- REST API with CRUD operations
- SOAP 1.1 availability endpoint
- WebSocket notifications
- JWT authentication
- Admin role authorization

### Service B: Seat Capacity Service

Responsible for managing available course seats.

Features:
- gRPC API
- Seat reservation
- Seat adjustment
- Seat release
- Availability queries

## Initial Configuration

| Resource ID | Initial Capacity |
|---|---:|
| 4380-R1 | 4400 |
| 4380-R2 | 4405 |
| 4380-R3 | 4410 |

### Business Rules

1. One active enrolment per team per course.
2. Maximum 5 seats per enrolment.
3. Reservations cannot exceed available capacity.
4. Failed operations must not change transaction data.
5. Duplicate cancellation must not release seats twice.

## Technology Stack

- Python 3.12
- FastAPI 0.168.3
- gRPC 1.86.1
- SOAP 1.1 with lxml
- WebSocket
- PyJWT 2.15.1
- Docker Desktop
- Kubernetes (kind)
- PowerShell Automation
- Git and GitHub
- pytest 9.2.0

Runtime dependency versions are recorded in requirements.txt.

## Local Setup

Create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

Install runtime dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Install testing dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest httpx
```

Create a local `.env` file containing `JWT_SECRET`.

Never commit `.env` to GitHub.

## Run Services Locally

Start Service B:

```powershell
.\.venv\Scripts\python.exe -m service_b.grpc_server
```

Start Service A in another terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn service_a.main:app --port 8000
```

REST documentation:

http://127.0.0.1:8000/docs

SOAP WSDL:

http://127.0.0.1:8000/soap?wsdl

## JWT Authentication

JWT tokens use HS256.

Validation includes:
- Signature
- Expiration
- Issuer: scm-4380
- Audience: scm-4380-api

Generate a development administrator token:

```powershell
.\.venv\Scripts\python.exe -c "from service_a.security import create_token; print(create_token('admin','admin'))"
```

Generate a development user token:

```powershell
.\.venv\Scripts\python.exe -c "from service_a.security import create_token; print(create_token('student','user'))"
```

Authenticated users can create and read enrolments.

Admin users can additionally update and delete enrolments.

These token-generation commands are intended for local testing only.

## Docker

Build images:

```powershell
docker build -t scm-4380-service-a:1.0 -f service_a/Dockerfile .
docker build -t scm-4380-service-b:1.0 -f service_b/Dockerfile .
```

Create network:

```powershell
docker network create scm-4380-network
```

Run Service B:

```powershell
docker run -d --name service-b --network scm-4380-network scm-4380-service-b:1.0
```

Run Service A:

```powershell
docker run -d --name service-a --network scm-4380-network -p 127.0.0.1:8010:8000 -e GRPC_SERVER=service-b:50051 --env-file .env scm-4380-service-a:1.0
```

### Docker Verification

Both Docker images were built successfully.

Both containers started successfully.

gRPC communication between Service A and Service B was verified.

The availability query returned:

```text
4400
```

## Kubernetes

### Configuration

- Cluster type: kind
- Kubernetes version: v1.36.1
- Namespace: scm-4380
- Replicas: 1 per service

Deployment files:

- k8s/namespace.yaml
- k8s/service-a.yaml
- k8s/service-b.yaml

The JWT_SECRET is supplied through a Kubernetes Secret.

Local Docker images must be available in the Kubernetes node's containerd image store.

### Apply Kubernetes Manifests

```powershell
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/service-b.yaml
kubectl apply -f k8s/service-a.yaml
```

### Check Pods

```powershell
kubectl get pods -n scm-4380
```

### Verified Kubernetes Deployment

Both microservices were successfully deployed.

| Service | Ready | Status |
|---|---|---|
| Service A | 1/1 | Running |
| Service B | 1/1 | Running |

Both Pods reported zero restarts during verification.

### gRPC Communication Test

Service A successfully contacted Service B inside Kubernetes.

Command:

```powershell
kubectl exec -n scm-4380 deployment/service-a -- python -c "from service_a.grpc_client import get_availability; print(get_availability('4380-R1'))"
```

Initial result:

```text
4400
```

### REST API Through Kubernetes

Port forwarding was configured using:

```powershell
kubectl port-forward -n scm-4380 service/service-a 8020:8000
```

Swagger was accessible at:

http://127.0.0.1:8020/docs

### JWT and REST Integration Test

A valid JWT token was used to create an enrolment.

Request:

```json
{
  "team_name": "Team Kubernetes",
  "course_id": "4380-R1",
  "seats": 3
}
```

Result:

```text
HTTP 201 Created
```

The response contained a generated UUID.

### Capacity Verification

Before reservation:

```text
4400
```

Seats reserved:

```text
3
```

After reservation:

```text
4397
```

This verified REST, JWT authentication and gRPC communication inside Kubernetes.

### Kubernetes Limitations

Images were manually imported into the Kubernetes node using containerd.

Automated image loading is not yet implemented in the deployment pipeline.

## CI/CD

Automation script:

`deploy.ps1`

The script includes:

1. Git commit verification
2. Python syntax checks
3. Automated pytest execution
4. Docker image builds
5. Kubernetes manifest application
6. Kubernetes rollout verification

Run using PowerShell:

```powershell
.\deploy.ps1
```

### CI/CD Status

The PowerShell script passed syntax validation.

Automated pytest tests passed independently.

Docker image builds and Kubernetes deployment were verified manually.

Full end-to-end pipeline execution is not yet verified.

Automated loading of Docker images into the kind cluster remains to be implemented.

## Automated Testing

Testing framework:

- pytest 9.2.0
- FastAPI TestClient
- httpx

Run tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

### Automated Test Results

```text
13 passed
1 deprecation warning
0 failed
```

Tests include:

1. Missing JWT returns HTTP 401.
2. Invalid JWT returns HTTP 401.
3. Non-admin PUT returns HTTP 403.
4. Admin GET returns HTTP 200.
5. More than five seats returns HTTP 422.

Evidence:

- tests/test_api.py
- test-results.log

### Manual Integration Tests

The following operations were tested:

- REST POST, GET, PUT and DELETE
- Duplicate enrolment rejection
- gRPC reservation, adjustment and release
- Duplicate cancellation rejection
- gRPC failure returning HTTP 503
- SOAP response and SOAP Fault
- WSDL validation using Zeep
- WebSocket created, updated and deleted notifications
- JWT authentication and admin authorization
- Docker container communication
- Kubernetes gRPC communication
- Kubernetes REST POST with JWT

Additional automated integration and failure tests are recommended.

## Reset Procedure

The system currently uses in-memory storage.

A local reset script is provided:

```powershell
.\reset.ps1
```

The script restarts the Service B and Service A Docker containers.

Verified after reset:

```text
4380-R1: 4400 available seats
```

Other configured initial capacities:

```text
4380-R2: 4405
4380-R3: 4410
```

The reset script applies to the local Docker containers, not Kubernetes Pods.

## Known Limitations

- In-memory data is lost when services restart.
- Service B REST and gRPC availability currently use separate in-memory state.
- Changing courses during PUT is not supported.
- Kubernetes images require manual import into containerd.
- Full CI/CD pipeline execution is not yet verified.
- Automated test coverage is incomplete.
- Local development gRPC uses an insecure channel.

## Security Notes

- Use dummy accounts and data.
- Never commit `.env` or JWT secrets.
- REST and WebSocket use JWT authentication.
- SOAP and gRPC are intended for isolated development environments.
- Do not expose development services publicly.
- Development token generation is not a production authentication system.

## External References

- FastAPI documentation
- Python gRPC documentation
- Docker documentation
- Kubernetes documentation
- PyJWT documentation
- Zeep documentation

Implementation developed for the individual SCM practical assignment.