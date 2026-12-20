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

Other dependency versions are recorded in requirements.txt.

## Local Setup

Create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create a local .env file containing JWT_SECRET.
Do not commit this file.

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

Generate a dummy administrator token:

```powershell
.\.venv\Scripts\python.exe -c "from service_a.security import create_token; print(create_token('admin','admin'))"
```

Generate a dummy user token:

```powershell
.\.venv\Scripts\python.exe -c "from service_a.security import create_token; print(create_token('student','user'))"
```

Admin users can update and delete enrolments.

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

## Kubernetes

Namespace:

scm-4380

Deployment files:

- k8s/namespace.yaml
- k8s/service-a.yaml
- k8s/service-b.yaml

Apply manifests:

```powershell
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/service-b.yaml
kubectl apply -f k8s/service-a.yaml
```

Check Pods:

```powershell
kubectl get pods -n scm-4380
```

The JWT_SECRET must be supplied through a Kubernetes Secret.

Local Docker images must be loaded into the kind cluster before deployment.

## CI/CD

Automation script:

deploy.ps1

Run using PowerShell:

```powershell
.\deploy.ps1
```

The current automation script performs Python syntax checks, Docker builds and Kubernetes manifest application.

Full automated tests, image loading and deployment verification are still being completed.

## Testing

Tests performed during development:

- REST POST, GET, PUT and DELETE
- Duplicate enrolment rejection
- gRPC reservation, adjustment and release
- Duplicate cancellation rejection
- gRPC failure returning HTTP 503
- SOAP response and SOAP Fault
- WSDL validation with Zeep
- WebSocket created, updated and deleted notifications
- JWT missing and invalid token rejection
- HTTP 403 for non-admin update
- Admin operations

Additional automated tests and deployment verification are required.

## Known Limitations

- In-memory storage resets on service restart.
- Service B REST and gRPC availability currently use separate in-memory state.
- Course changes during PUT are not supported.
- Kubernetes image loading and successful Pod startup are not yet verified.
- The CI/CD pipeline requires further testing.

## Security Notes

- Use dummy accounts and data.
- Never commit .env or JWT secrets.
- REST and WebSocket use JWT authentication.
- SOAP and gRPC are intended for isolated local development only.
- Do not expose development services publicly.

## External References

- FastAPI documentation
- Python gRPC documentation
- Docker documentation
- Kubernetes documentation
- PyJWT documentation
- Zeep documentation

Implementation developed for the individual SCM practical assignment.
## Automated Test Results

Automated tests were executed using pytest 9.2.0.

Results:
- 5 tests passed
- 1 deprecation warning
- 0 failed tests

Test command:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

Evidence:
- tests/test_api.py
- test-results.log

## Reset Procedure

The project uses in-memory storage.

A local reset script is provided:

```powershell
.\reset.ps1
```

The script restarts Service B and Service A Docker containers.

Verified after reset:
- 4380-R1: 4400 available seats

The other two initial capacities are configured as:
- 4380-R2: 4405
- 4380-R3: 4410

## Deployment Status

### Docker
- Both images built successfully.
- Both containers started successfully.
- gRPC communication between containers verified.

### Kubernetes
- Local kind cluster is active.
- Namespace scm-4380 created.
- JWT Secret created.
- Kubernetes manifests prepared.
- Service B Pod currently reports ErrImageNeverPull.
- Successful Kubernetes deployment is not yet verified.

### CI/CD
- PowerShell automation script prepared.
- Automated pytest tests passed separately.
- Full end-to-end pipeline execution is not yet verified.