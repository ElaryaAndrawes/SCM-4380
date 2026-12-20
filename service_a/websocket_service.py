import os
import grpc
import jwt

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from dotenv import load_dotenv

from service_a.grpc_client import get_availability

load_dotenv()

router = APIRouter()

subscribers = {}

JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ISSUER = "scm-4380"
JWT_AUDIENCE = "scm-4380-api"


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):

    # Check JWT before accepting the connection
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=1008)
        return

    if not JWT_SECRET:
        await websocket.close(code=1008)
        return

    try:
        jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={
                "require": ["exp", "iss", "aud", "sub"]
            }
        )

    except jwt.InvalidTokenError:
        await websocket.close(code=1008)
        return

    # Accept connection only after successful JWT validation
    await websocket.accept()

    subscribed_resources = set()

    try:
        while True:
            data = await websocket.receive_json()

            if not isinstance(data, dict):
                await websocket.send_json({
                    "error": "Invalid JSON message"
                })
                continue

            if data.get("action") != "subscribe":
                await websocket.send_json({
                    "error": "Invalid action"
                })
                continue

            resource_id = data.get("resource_id")

            if not isinstance(resource_id, str) or not resource_id.strip():
                await websocket.send_json({
                    "error": "Invalid resource ID"
                })
                continue

            try:
                remaining = get_availability(resource_id)

            except grpc.RpcError:
                await websocket.send_json({
                    "error": "Resource not found or unavailable"
                })
                continue

            subscribers.setdefault(resource_id, set()).add(websocket)
            subscribed_resources.add(resource_id)

            await websocket.send_json({
                "status": "subscribed",
                "resource_id": resource_id,
                "remaining_capacity": remaining
            })

    except WebSocketDisconnect:
        pass

    finally:
        for resource_id in subscribed_resources:
            subscribers.get(resource_id, set()).discard(websocket)


async def notify_subscribers(
    transaction_id,
    resource_id,
    event_type,
    remaining_capacity
):

    event = {
        "transaction_id": str(transaction_id),
        "resource_id": resource_id,
        "event_type": event_type,
        "remaining_capacity": remaining_capacity
    }

    for websocket in list(subscribers.get(resource_id, set())):
        try:
            await websocket.send_json(event)

        except Exception:
            subscribers[resource_id].discard(websocket)