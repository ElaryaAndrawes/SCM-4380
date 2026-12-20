from fastapi.testclient import TestClient

from service_a.main import app
from service_a.security import create_token

client = TestClient(app)


def test_missing_token():
    response = client.get("/enrolments")
    assert response.status_code == 401


def test_invalid_token():
    response = client.get(
        "/enrolments",
        headers={"Authorization": "Bearer invalid.token"}
    )
    assert response.status_code == 401


def test_user_cannot_update():
    token = create_token("student", "user")

    response = client.put(
        "/enrolments/test-id",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "team_name": "Test Team",
            "course_id": "4380-R1",
            "seats": 2
        }
    )

    assert response.status_code == 403


def test_admin_can_read():
    token = create_token("admin", "admin")

    response = client.get(
        "/enrolments",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_invalid_seats():
    token = create_token("admin", "admin")

    response = client.post(
        "/enrolments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "team_name": "Invalid Team",
            "course_id": "4380-R1",
            "seats": 6
        }
    )

    assert response.status_code == 422
