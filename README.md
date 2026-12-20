# SCM-4380: Training Management System

## Assignment Information

- Course: Software Configuration Management
- Instructor: Dr. Youssef Senousy
- Assignment Number: 4380
- Project: Training Management System
- Namespace: scm-4380
- Assignment Type: Individual

## Project Description

SCM-4380 is a distributed Training Management System consisting of two independently runnable microservices.

The system manages course enrolments and seat availability using REST, SOAP, gRPC and WebSocket communication.

## System Architecture

### Service A: Enrolment Service

Service A owns enrolment transactions.

Responsibilities:
- REST API for enrolment CRUD operations
- SOAP 1.1 availability endpoint
- WebSocket subscriptions and notifications
- JWT authentication
- Role-based authorization
- Communication with Service B using gRPC

### Service B: Seat Capacity Service

Service B owns resource availability.

Responsibilities:
- gRPC availability queries
- Seat reservations
- Seat adjustments
- Seat releases
- Capacity validation
- Duplicate release prevention

### Communication Flow

1. A client sends a REST request to Service A.
2. Service A validates the request and JWT token.
3. Service A calls Service B using gRPC.
4. Service B validates and updates seat availability.
5. Service A updates the enrolment transaction.
6. Service A sends a WebSocket notification to subscribed clients.

SOAP provides a read-only availability interface that retrieves capacity information through gRPC.

## Initial Configuration

| Resource ID | Initial Capacity |
|---|---:|
| 4380-R1 | 4400 |
| 4380-R2 | 4405 |
| 4380-R3 | 4410 |

Configuration file:

`assignment-config.json`

### Business Rules

1. One active enrolment per team per course.
2. Maximum 5 seats per enrolment.
3. Reservations cannot exceed available capacity.
4. Failed transactions must not change enrolment state.
5. Duplicate cancellation must not release seats twice.

## Technology Stack

- Python 3.12
- FastAPI 0.168.3
- gRPC 1.86.1
- Protocol Buffers
- SOAP 1.1
- lxml
- WebSocket
- PyJWT 2.15.1
- Docker Desktop
- Kubernetes v1.36.1
- kind
- PowerShell Automation
- pytest 9.2.0
- httpx
- Git and GitHub

Runtime dependency versions are recorded in `requirements.txt`.

## Project Structure

Main files and directories:

- `service_a/main.py`: REST API and application configuration
- `service_a/grpc_client.py`: gRPC client
- `service_a/soap_service.py`: SOAP endpoint
- `service_a/websocket_service.py`: WebSocket service
- `service_a/security.py`: JWT security
- `service_b/grpc_server.py`: gRPC capacity server
- `service_b/main.py`: Service B REST application
- `availability.proto`: Protocol Buffers contract
- `availability.wsdl`: SOAP contract
- `availability_pb2.py`: Generated protobuf messages
- `availability_pb2_grpc.py`: Generated gRPC stubs
- `websocket_client.py`: WebSocket console client
- `soap_request.xml`: SOAP request example
- `assignment-config.json`: Assignment configuration
- `deploy.ps1`: Automated build, test and deployment
- `reset.ps1`: Local Docker reset script
- `requirements.txt`: Runtime dependencies
- `tests/`: Automated tests
- `k8s/`: Kubernetes manifests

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

Create a local `.env` file containing a randomly generated `JWT_SECRET`.

Example generation command:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; from pathlib import Path; Path('.env').write_text('JWT_SECRET=' + secrets.token_hex(32) + '\n')"
```

Do not commit `.env` to GitHub.

## Running Services Locally

Start Service B:

```powershell
.\.venv\Scripts\python.exe -m service_b.grpc_server
```

Start Service A in another terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn service_a.main:app --port 8000
```

REST Swagger documentation:

http://127.0.0.1:8000/docs

SOAP WSDL:

http://127.0.0.1:8000/soap?wsdl

## REST API

Service A provides:

- POST `/enrolments`
- GET `/enrolments`
- GET `/enrolments/{enrolment_id}`
- PUT `/enrolments/{enrolment_id}`
- DELETE `/enrolments/{enrolment_id}`

### Example POST Request

```json
{
  "team_name": "Team Alpha",
  "course_id": "4380-R1",
  "seats": 3
}
```

A successful request returns HTTP 201 and a generated transaction UUID.

Input validation includes:
- Non-empty team name
- Valid seat count from 1 to 5
- Duplicate enrolment rejection
- Capacity validation through gRPC

## gRPC API

Service B provides:

- GetAvailability
- ReserveSeats
- AdjustSeats
- ReleaseSeats

The contract is defined in:

`availability.proto`

Generated Python files:

- `availability_pb2.py`
- `availability_pb2_grpc.py`

gRPC validates resource IDs, reservation details and capacity constraints.

Duplicate releases are rejected.

## SOAP API

Service A provides a SOAP 1.1 endpoint:

POST `/soap`

The SOAP contract is available in:

`availability.wsdl`

The operation retrieves remaining capacity through Service B using gRPC.

SOAP tests cover:
- Valid availability response
- Invalid resource ID
- Missing resource ID
- Invalid XML
- Unavailable capacity service

A sample SOAP request is provided in:

`soap_request.xml`

## WebSocket API

Endpoint:

`/ws`

Clients subscribe using JSON:

```json
{
  "action": "subscribe",
  "resource_id": "4380-R1"
}
```

A successful subscription receives an acknowledgement containing the resource ID and remaining capacity.

### Notification Events

After successful REST transactions, subscribers receive events containing:

- transaction_id
- resource_id
- event_type
- remaining_capacity

Supported event types:

- created
- updated
- deleted

The WebSocket implementation was tested using a persistent console connection.

Automated tests also verify the three notification types on the same connection.

## JWT Security

REST requests and WebSocket connections are protected using signed JWT tokens.

Algorithm:

HS256

JWT validation includes:
- Signature
- Expiration
- Issuer
- Audience

Issuer:

`scm-4380`

Audience:

`scm-4380-api`

### Generate Admin Token

```powershell
.\.venv\Scripts\python.exe -c "from service_a.security import create_token; print(create_token('admin','admin'))"
```

### Generate User Token

```powershell
.\.venv\Scripts\python.exe -c "from service_a.security import create_token; print(create_token('student','user'))"
```

These commands are intended for local development only.

### Authorization Rules

- Authenticated users can create and read enrolments.
- Administrators can update and delete enrolments.
- Missing JWT returns HTTP 401.
- Invalid JWT returns HTTP 401.
- Non-admin PUT and DELETE are restricted.

JWT secrets are supplied at runtime and excluded from Git.

## Docker

### Build Images

```powershell
docker build -t scm-4380-service-a:1.0 -f service_a/Dockerfile .
docker build -t scm-4380-service-b:1.0 -f service_b/Dockerfile .
```

### Create Docker Network

```powershell
docker network create scm-4380-network
```

### Run Service B

```powershell
docker run -d --name service-b --network scm-4380-network scm-4380-service-b:1.0
```

### Run Service A

```powershell
docker run -d --name service-a --network scm-4380-network -p 127.0.0.1:8010:8000 -e GRPC_SERVER=service-b:50051 --env-file .env scm-4380-service-a:1.0
```

### Docker Verification

Both images were built successfully.

Both containers started successfully.

Service A successfully contacted Service B using gRPC.

Verified availability:

```text
4400
```

## Kubernetes

### Configuration

- Cluster type: kind
- Kubernetes version: v1.36.1
- Namespace: scm-4380
- One replica per service

Kubernetes manifests:

- `k8s/namespace.yaml`
- `k8s/service-a.yaml`
- `k8s/service-b.yaml`

JWT_SECRET is supplied through a Kubernetes Secret.

### Deploy Services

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

Both services reached:

```text
1/1 Running
```

Kubernetes rollout verification succeeded for both services.

### gRPC Integration Test

Service A successfully contacted Service B from inside Kubernetes.

```powershell
kubectl exec -n scm-4380 deployment/service-a -- python -c "from service_a.grpc_client import get_availability; print(get_availability('4380-R1'))"
```

Verified result:

```text
4400
```

### Kubernetes REST API

Port forwarding:

```powershell
kubectl port-forward -n scm-4380 service/service-a 8020:8000
```

Swagger:

http://127.0.0.1:8020/docs

### Kubernetes Integration Test

A REST POST request was executed using a valid JWT.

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

Capacity before reservation:

```text
4400
```

Capacity after reservation:

```text
4397
```

This verified REST, JWT authentication and gRPC communication inside Kubernetes.

### Rolling Update Verification

Kubernetes Deployments were restarted successfully.

New Pods reached:

```text
1/1 Running
```

The gRPC availability query succeeded after the restart.

Because the system uses in-memory storage, restarting the services resets their local state.

## CI/CD Automation

Automation script:

`deploy.ps1`

The PowerShell pipeline performs:

1. Git commit verification
2. Python syntax validation
3. Automated pytest execution
4. Docker image builds
5. Kubernetes node and namespace checks
6. Temporary image loader creation
7. Docker image export
8. Automatic image import into Kubernetes containerd
9. Kubernetes manifest deployment
10. Automatic rollout restart
11. Deployment rollout verification
12. Temporary image loader cleanup

### Run Pipeline

```powershell
.\deploy.ps1
```

### CI/CD Results

The automated pipeline was executed successfully.

Verified result:

```text
PIPELINE COMPLETED SUCCESSFULLY
```

The pipeline was verified with 13 automated tests.

The expanded 36-test suite passed separately.

### Pipeline Evidence

- `pipeline.log`
- `test-results.log`

The image loader uses privileged access to the Kubernetes node.

This method is intended for an isolated local development cluster only.

## Automated Testing

Testing framework:

- pytest 9.2.0
- FastAPI TestClient
- httpx
- unittest.mock

Run all tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

### Automated Test Results

```text
36 passed
1 deprecation warning
0 failed
```

All 36 automated tests passed successfully.

The suite includes isolated unit tests with mocks and API-level tests.

Manual integration tests were also performed.

### Test Coverage

#### REST and Security

- REST CRUD
- Missing JWT
- Invalid JWT
- Admin authorization
- Non-admin rejection
- Duplicate enrolment
- Business-rule boundaries
- Maximum seat validation
- Insufficient capacity
- Failed gRPC operations
- Duplicate deletion

#### SOAP

- Valid SOAP response
- Invalid resource ID
- Missing resource ID
- Invalid XML
- Unavailable gRPC service

#### WebSocket

- Missing JWT
- Invalid JWT
- Valid subscription
- Invalid resource
- Invalid action
- Created notification
- Updated notification
- Deleted notification
- All notifications on one persistent connection

#### gRPC

- Initial capacity
- Successful reservation
- Insufficient capacity
- Seat adjustment
- Seat release
- Duplicate release

### Test Files

- `tests/test_api.py`
- `tests/test_enrolments.py`
- `tests/test_soap.py`
- `tests/test_websocket.py`
- `tests/test_grpc.py`

### Test Evidence

`test-results.log`

## Reset Procedure

The system currently uses in-memory storage.

Local reset script:

```powershell
.\reset.ps1
```

The script restarts Service B and Service A Docker containers.

Verified after reset:

```text
4380-R1: 4400
```

Other initial capacities:

```text
4380-R2: 4405
4380-R3: 4410
```

The reset script applies to local Docker containers.

Kubernetes Pods use separate in-memory state.

## Known Limitations

- In-memory state is lost when services restart.
- Service B REST and gRPC availability currently use separate in-memory state.
- Changing courses during PUT is not supported.
- Kubernetes deployment uses fixed image tags and rollout restarts.
- The privileged image loader is intended for local development only.
- Automated tests do not cover every possible integration scenario.
- gRPC uses an insecure channel in the isolated development environment.

## Security Notes

- Dummy accounts and data are used.
- JWT secrets are stored outside Git.
- The JWT secret was rotated during development.
- REST and WebSocket require JWT authentication.
- SOAP and gRPC are intended for isolated local development.
- Development services must not be exposed publicly.
- Token generation commands are for testing, not production authentication.

## External References

- FastAPI documentation
- Python gRPC documentation
- Docker documentation
- Kubernetes documentation
- PyJWT documentation
- Zeep documentation

Implementation developed for the individual SCM practical assignment.