import pytest
import grpc

from unittest.mock import patch
from fastapi.testclient import TestClient

from service_a.main import app, enrolments
from service_a.security import create_token


client = TestClient(app)

TOKEN = create_token("admin", "admin")

HEADERS = {
    "Authorization": f"Bearer {TOKEN}"
}


@pytest.fixture(autouse=True)
def clear_enrolments():
    enrolments.clear()
    yield
    enrolments.clear()


def test_create_enrolment():
    with patch("service_a.main.reserve_seats", return_value=4397):
        response = client.post(
            "/enrolments",
            headers=HEADERS,
            json={
                "team_name": "Test Team",
                "course_id": "4380-R1",
                "seats": 3
            }
        )

    assert response.status_code == 201
    assert response.json()["seats"] == 3
    assert "id" in response.json()


def test_duplicate_enrolment():
    with patch("service_a.main.reserve_seats", return_value=4397):
        data = {
            "team_name": "Test Team",
            "course_id": "4380-R1",
            "seats": 3
        }

        first = client.post(
            "/enrolments",
            headers=HEADERS,
            json=data
        )

        second = client.post(
            "/enrolments",
            headers=HEADERS,
            json=data
        )

    assert first.status_code == 201
    assert second.status_code == 409


def test_update_enrolment():
    with (
        patch("service_a.main.reserve_seats", return_value=4397),
        patch("service_a.main.adjust_seats", return_value=4395)
    ):
        created = client.post(
            "/enrolments",
            headers=HEADERS,
            json={
                "team_name": "Test Team",
                "course_id": "4380-R1",
                "seats": 3
            }
        )

        enrolment_id = created.json()["id"]

        response = client.put(
            f"/enrolments/{enrolment_id}",
            headers=HEADERS,
            json={
                "team_name": "Test Team",
                "course_id": "4380-R1",
                "seats": 5
            }
        )

    assert response.status_code == 200
    assert response.json()["seats"] == 5


def test_delete_enrolment():
    with (
        patch("service_a.main.reserve_seats", return_value=4397),
        patch("service_a.main.release_seats", return_value=4400)
    ):
        created = client.post(
            "/enrolments",
            headers=HEADERS,
            json={
                "team_name": "Test Team",
                "course_id": "4380-R1",
                "seats": 3
            }
        )

        enrolment_id = created.json()["id"]

        response = client.delete(
            f"/enrolments/{enrolment_id}",
            headers=HEADERS
        )

    assert response.status_code == 200
    assert enrolment_id not in enrolments


def test_grpc_failure_does_not_save():

    error = grpc.RpcError()
    error.code = lambda: grpc.StatusCode.UNAVAILABLE

    with patch(
        "service_a.main.reserve_seats",
        side_effect=error
    ):
        response = client.post(
            "/enrolments",
            headers=HEADERS,
            json={
                "team_name": "Failure Test",
                "course_id": "4380-R1",
                "seats": 2
            }
        )

    assert response.status_code == 503
    assert len(enrolments) == 0