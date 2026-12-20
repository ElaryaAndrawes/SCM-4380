import pytest
import grpc

from unittest.mock import patch
from fastapi.testclient import TestClient

from service_a.main import app, enrolments
from service_a.security import create_token


client = TestClient(app)


# ==========================================
# Fixtures
# ==========================================

@pytest.fixture(autouse=True)
def clear_enrolments():
    enrolments.clear()
    yield
    enrolments.clear()


@pytest.fixture
def headers():
    token = create_token("admin", "admin")
    return {
        "Authorization": f"Bearer {token}"
    }


# ==========================================
# Helpers
# ==========================================

def sample_enrolment(seats=3):
    return {
        "team_name": "Test Team",
        "course_id": "4380-R1",
        "seats": seats
    }


def grpc_error(status):
    error = grpc.RpcError()
    error.code = lambda: status
    return error


# ==========================================
# Test 1: Create Enrolment
# ==========================================

def test_create_enrolment(headers):

    with patch(
        "service_a.main.reserve_seats",
        return_value=4397
    ):
        response = client.post(
            "/enrolments",
            headers=headers,
            json=sample_enrolment()
        )

    assert response.status_code == 201
    assert response.json()["seats"] == 3
    assert "id" in response.json()


# ==========================================
# Test 2: Duplicate Enrolment
# ==========================================

def test_duplicate_enrolment(headers):

    with patch(
        "service_a.main.reserve_seats",
        return_value=4397
    ):
        first = client.post(
            "/enrolments",
            headers=headers,
            json=sample_enrolment()
        )

        second = client.post(
            "/enrolments",
            headers=headers,
            json=sample_enrolment()
        )

    assert first.status_code == 201
    assert second.status_code == 409


# ==========================================
# Test 3: Update Enrolment
# ==========================================

def test_update_enrolment(headers):

    with (
        patch("service_a.main.reserve_seats", return_value=4397),
        patch("service_a.main.adjust_seats", return_value=4395)
    ):
        created = client.post(
            "/enrolments",
            headers=headers,
            json=sample_enrolment()
        )

        assert created.status_code == 201

        enrolment_id = created.json()["id"]

        response = client.put(
            f"/enrolments/{enrolment_id}",
            headers=headers,
            json=sample_enrolment(seats=5)
        )

    assert response.status_code == 200
    assert response.json()["seats"] == 5


# ==========================================
# Test 4: Delete Enrolment
# ==========================================

def test_delete_enrolment(headers):

    with (
        patch("service_a.main.reserve_seats", return_value=4397),
        patch("service_a.main.release_seats", return_value=4400)
    ):
        created = client.post(
            "/enrolments",
            headers=headers,
            json=sample_enrolment()
        )

        assert created.status_code == 201

        enrolment_id = created.json()["id"]

        response = client.delete(
            f"/enrolments/{enrolment_id}",
            headers=headers
        )

    assert response.status_code == 200
    assert enrolment_id not in enrolments


# ==========================================
# Test 5: gRPC Reservation Failure
# ==========================================

def test_grpc_failure_does_not_save(headers):

    with patch(
        "service_a.main.reserve_seats",
        side_effect=grpc_error(grpc.StatusCode.UNAVAILABLE)
    ):
        response = client.post(
            "/enrolments",
            headers=headers,
            json=sample_enrolment(seats=2)
        )

    assert response.status_code == 503
    assert len(enrolments) == 0


# ==========================================
# Test 6: gRPC Update Failure
# ==========================================

def test_update_grpc_failure(headers):

    enrolments["test-update-id"] = {
        "id": "test-update-id",
        "team_name": "Test Team",
        "course_id": "4380-R1",
        "seats": 3
    }

    with patch(
        "service_a.main.adjust_seats",
        side_effect=grpc_error(grpc.StatusCode.UNAVAILABLE)
    ):
        response = client.put(
            "/enrolments/test-update-id",
            headers=headers,
            json=sample_enrolment(seats=5)
        )

    assert response.status_code == 503
    assert enrolments["test-update-id"]["seats"] == 3


# ==========================================
# Test 7: gRPC Delete Failure
# ==========================================

def test_delete_grpc_failure(headers):

    enrolments["test-delete-id"] = {
        "id": "test-delete-id",
        "team_name": "Test Team",
        "course_id": "4380-R1",
        "seats": 3
    }

    with patch(
        "service_a.main.release_seats",
        side_effect=grpc_error(grpc.StatusCode.UNAVAILABLE)
    ):
        response = client.delete(
            "/enrolments/test-delete-id",
            headers=headers
        )

    assert response.status_code == 503
    assert "test-delete-id" in enrolments


# ==========================================
# Test 8: Duplicate Delete
# ==========================================

def test_duplicate_delete(headers):

    enrolments["test-duplicate-id"] = {
        "id": "test-duplicate-id",
        "team_name": "Test Team",
        "course_id": "4380-R1",
        "seats": 3
    }

    with patch(
        "service_a.main.release_seats",
        return_value=4400
    ) as mock_release:

        first = client.delete(
            "/enrolments/test-duplicate-id",
            headers=headers
        )

        second = client.delete(
            "/enrolments/test-duplicate-id",
            headers=headers
        )

    assert first.status_code == 200
    assert second.status_code == 404
    assert mock_release.call_count == 1


# ==========================================
# Test 9: Maximum Five Seats
# ==========================================

def test_maximum_five_seats(headers):

    with patch(
        "service_a.main.reserve_seats",
        return_value=4395
    ):
        response = client.post(
            "/enrolments",
            headers=headers,
            json={
                "team_name": "Boundary Team",
                "course_id": "4380-R1",
                "seats": 5
            }
        )

    assert response.status_code == 201
    assert response.json()["seats"] == 5


# ==========================================
# Test 10: More Than Five Seats
# ==========================================

def test_more_than_five_seats(headers):

    response = client.post(
        "/enrolments",
        headers=headers,
        json={
            "team_name": "Invalid Boundary Team",
            "course_id": "4380-R1",
            "seats": 6
        }
    )

    assert response.status_code == 422


# ==========================================
# Test 11: Insufficient Capacity
# ==========================================

def test_insufficient_capacity(headers):

    with patch(
        "service_a.main.reserve_seats",
        side_effect=grpc_error(
            grpc.StatusCode.RESOURCE_EXHAUSTED
        )
    ):
        response = client.post(
            "/enrolments",
            headers=headers,
            json={
                "team_name": "Capacity Test",
                "course_id": "4380-R1",
                "seats": 5
            }
        )

    assert response.status_code == 409
    assert len(enrolments) == 0