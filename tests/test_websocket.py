import pytest
import grpc

from unittest.mock import patch
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from service_a.main import app, enrolments
from service_a.security import create_token


client = TestClient(app)


# ==========================================
# Fixtures and Helpers
# ==========================================

@pytest.fixture(autouse=True)
def clear_test_enrolments():
    enrolments.clear()
    yield
    enrolments.clear()


def websocket_url(token=None):
    if token is None:
        return "/ws"

    return f"/ws?token={token}"


def admin_token():
    return create_token("admin", "admin")


def auth_headers(token):
    return {
        "Authorization": f"Bearer {token}"
    }


def grpc_error(status):
    error = grpc.RpcError()
    error.code = lambda: status
    return error


def subscribe(ws, resource_id="4380-R1"):
    ws.send_json({
        "action": "subscribe",
        "resource_id": resource_id
    })

    return ws.receive_json()


# ==========================================
# Test 1: Missing JWT
# ==========================================

def test_websocket_missing_token():

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws"):
            pass


# ==========================================
# Test 2: Invalid JWT
# ==========================================

def test_websocket_invalid_token():

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/ws?token=invalid.token.test"
        ):
            pass


# ==========================================
# Test 3: Valid JWT and Subscription
# ==========================================

def test_websocket_valid_token():

    token = admin_token()

    with client.websocket_connect(websocket_url(token)) as ws:

        with patch(
            "service_a.websocket_service.get_availability",
            return_value=4400
        ):
            response = subscribe(ws)

        assert response["status"] == "subscribed"
        assert response["resource_id"] == "4380-R1"
        assert response["remaining_capacity"] == 4400


# ==========================================
# Test 4: Invalid Resource
# ==========================================

def test_websocket_invalid_resource():

    token = admin_token()

    with client.websocket_connect(websocket_url(token)) as ws:

        with patch(
            "service_a.websocket_service.get_availability",
            side_effect=grpc_error(grpc.StatusCode.NOT_FOUND)
        ):
            response = subscribe(ws, "INVALID-R99")

        assert response["error"] == (
            "Resource not found or unavailable"
        )


# ==========================================
# Test 5: Invalid Action
# ==========================================

def test_websocket_invalid_action():

    token = admin_token()

    with client.websocket_connect(websocket_url(token)) as ws:

        ws.send_json({
            "action": "wrong_action",
            "resource_id": "4380-R1"
        })

        response = ws.receive_json()

        assert response["error"] == "Invalid action"


# ==========================================
# Test 6: Created Notification
# ==========================================

def test_websocket_created_notification():

    token = admin_token()

    with client.websocket_connect(websocket_url(token)) as ws:

        with patch(
            "service_a.websocket_service.get_availability",
            return_value=4400
        ):
            acknowledgement = subscribe(ws)

        assert acknowledgement["status"] == "subscribed"

        with patch(
            "service_a.main.reserve_seats",
            return_value=4397
        ):
            response = client.post(
                "/enrolments",
                headers=auth_headers(token),
                json={
                    "team_name": "WS Created Team",
                    "course_id": "4380-R1",
                    "seats": 3
                }
            )

        assert response.status_code == 201

        event = ws.receive_json()

        assert event["event_type"] == "created"
        assert event["resource_id"] == "4380-R1"
        assert event["remaining_capacity"] == 4397
        assert event["transaction_id"] == response.json()["id"]


# ==========================================
# Test 7: Updated Notification
# ==========================================

def test_websocket_updated_notification():

    token = admin_token()

    enrolments["ws-update-id"] = {
        "id": "ws-update-id",
        "team_name": "WS Update Team",
        "course_id": "4380-R1",
        "seats": 3
    }

    with client.websocket_connect(websocket_url(token)) as ws:

        with patch(
            "service_a.websocket_service.get_availability",
            return_value=4397
        ):
            acknowledgement = subscribe(ws)

        assert acknowledgement["status"] == "subscribed"

        with patch(
            "service_a.main.adjust_seats",
            return_value=4395
        ):
            response = client.put(
                "/enrolments/ws-update-id",
                headers=auth_headers(token),
                json={
                    "team_name": "WS Update Team",
                    "course_id": "4380-R1",
                    "seats": 5
                }
            )

        assert response.status_code == 200

        event = ws.receive_json()

        assert event["event_type"] == "updated"
        assert event["transaction_id"] == "ws-update-id"
        assert event["resource_id"] == "4380-R1"
        assert event["remaining_capacity"] == 4395


# ==========================================
# Test 8: Deleted Notification
# ==========================================

def test_websocket_deleted_notification():

    token = admin_token()

    enrolments["ws-delete-id"] = {
        "id": "ws-delete-id",
        "team_name": "WS Delete Team",
        "course_id": "4380-R1",
        "seats": 5
    }

    with client.websocket_connect(websocket_url(token)) as ws:

        with patch(
            "service_a.websocket_service.get_availability",
            return_value=4395
        ):
            acknowledgement = subscribe(ws)

        assert acknowledgement["status"] == "subscribed"

        with patch(
            "service_a.main.release_seats",
            return_value=4400
        ):
            response = client.delete(
                "/enrolments/ws-delete-id",
                headers=auth_headers(token)
            )

        assert response.status_code == 200

        event = ws.receive_json()

        assert event["event_type"] == "deleted"
        assert event["transaction_id"] == "ws-delete-id"
        assert event["resource_id"] == "4380-R1"
        assert event["remaining_capacity"] == 4400


# ==========================================
# Test 9: All Notifications on Same Connection
# ==========================================

def test_all_notifications_same_connection():

    token = admin_token()
    headers = auth_headers(token)

    with client.websocket_connect(websocket_url(token)) as ws:

        # Subscribe once
        with patch(
            "service_a.websocket_service.get_availability",
            return_value=4400
        ):
            acknowledgement = subscribe(ws)

        assert acknowledgement["status"] == "subscribed"

        # POST: Create enrolment
        with patch(
            "service_a.main.reserve_seats",
            return_value=4397
        ):
            created = client.post(
                "/enrolments",
                headers=headers,
                json={
                    "team_name": "Full WS Test",
                    "course_id": "4380-R1",
                    "seats": 3
                }
            )

        assert created.status_code == 201

        enrolment_id = created.json()["id"]

        event1 = ws.receive_json()

        assert event1["event_type"] == "created"
        assert event1["resource_id"] == "4380-R1"
        assert event1["remaining_capacity"] == 4397
        assert event1["transaction_id"] == enrolment_id

        # PUT: Update enrolment
        with patch(
            "service_a.main.adjust_seats",
            return_value=4395
        ):
            updated = client.put(
                f"/enrolments/{enrolment_id}",
                headers=headers,
                json={
                    "team_name": "Full WS Test",
                    "course_id": "4380-R1",
                    "seats": 5
                }
            )

        assert updated.status_code == 200

        event2 = ws.receive_json()

        assert event2["event_type"] == "updated"
        assert event2["resource_id"] == "4380-R1"
        assert event2["remaining_capacity"] == 4395
        assert event2["transaction_id"] == enrolment_id

        # DELETE: Cancel enrolment
        with patch(
            "service_a.main.release_seats",
            return_value=4400
        ):
            deleted = client.delete(
                f"/enrolments/{enrolment_id}",
                headers=headers
            )

        assert deleted.status_code == 200

        event3 = ws.receive_json()

        assert event3["event_type"] == "deleted"
        assert event3["resource_id"] == "4380-R1"
        assert event3["remaining_capacity"] == 4400
        assert event3["transaction_id"] == enrolment_id