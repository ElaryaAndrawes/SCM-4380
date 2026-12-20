import pytest
import grpc

from unittest.mock import Mock

import availability_pb2

from service_b import grpc_server


@pytest.fixture(autouse=True)
def reset_test_state():
    grpc_server.capacities.clear()
    grpc_server.capacities.update(
        grpc_server.INITIAL_CAPACITIES
    )
    grpc_server.reservations.clear()

    yield

    grpc_server.capacities.clear()
    grpc_server.capacities.update(
        grpc_server.INITIAL_CAPACITIES
    )
    grpc_server.reservations.clear()


@pytest.fixture
def service():
    return grpc_server.AvailabilityService()


@pytest.fixture
def context():
    ctx = Mock()

    def abort(code, message):
        error = grpc.RpcError()
        error.code = lambda: code
        raise error

    ctx.abort.side_effect = abort
    return ctx


def reserve_request(transaction_id="test-1", seats=3):
    return availability_pb2.ChangeSeatsRequest(
        resource_id="4380-R1",
        seats=seats,
        transaction_id=transaction_id
    )


def availability(service, context):
    response = service.GetAvailability(
        availability_pb2.AvailabilityRequest(
            resource_id="4380-R1"
        ),
        context
    )
    return response.remaining_capacity


# Test 1: Initial capacity
def test_initial_capacity(service, context):
    assert availability(service, context) == 4400


# Test 2: Successful reservation
def test_reserve_seats(service, context):
    response = service.ReserveSeats(
        reserve_request(),
        context
    )

    assert response.remaining_capacity == 4397
    assert availability(service, context) == 4397


# Test 3: Insufficient capacity
def test_insufficient_capacity(service, context):
    initial = availability(service, context)

    with pytest.raises(grpc.RpcError):
        service.ReserveSeats(
            reserve_request(seats=5000),
            context
        )

    assert availability(service, context) == initial
    assert grpc_server.reservations == {}


# Test 4: Adjust reservation
def test_adjust_seats(service, context):
    service.ReserveSeats(
        reserve_request(),
        context
    )

    response = service.AdjustSeats(
        availability_pb2.AdjustSeatsRequest(
            resource_id="4380-R1",
            old_seats=3,
            new_seats=5,
            transaction_id="test-1"
        ),
        context
    )

    assert response.remaining_capacity == 4395
    assert availability(service, context) == 4395


# Test 5: Release reservation
def test_release_seats(service, context):
    service.ReserveSeats(
        reserve_request(),
        context
    )

    response = service.ReleaseSeats(
        reserve_request(),
        context
    )

    assert response.remaining_capacity == 4400
    assert availability(service, context) == 4400


# Test 6: Duplicate release
def test_duplicate_release(service, context):
    service.ReserveSeats(
        reserve_request(),
        context
    )

    service.ReleaseSeats(
        reserve_request(),
        context
    )

    with pytest.raises(grpc.RpcError):
        service.ReleaseSeats(
            reserve_request(),
            context
        )

    assert availability(service, context) == 4400