import uuid

from fastapi.testclient import TestClient

from service_a.grpc_client import (
    get_availability,
    reserve_seats,
    release_seats
)

from service_b.main import app


resource_id = "4380-R1"
transaction_id = str(uuid.uuid4())

client = TestClient(app)

before = get_availability(resource_id)
reserved = False

try:
    reserve_seats(resource_id, 1, transaction_id)
    reserved = True

    grpc_after = get_availability(resource_id)

    response = client.get(
        f"/availability/{resource_id}"
    )

    assert response.status_code == 200

    rest_after = response.json()["remaining_capacity"]

    print("Before:", before)
    print("gRPC after:", grpc_after)
    print("REST after:", rest_after)

    assert grpc_after == before - 1
    assert rest_after == grpc_after

    print("MATCH: True")

finally:
    if reserved:
        release_seats(resource_id, 1, transaction_id)

        restored = get_availability(resource_id)
        print("Restored:", restored)

        assert restored == before