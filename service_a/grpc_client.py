import os
import grpc

import availability_pb2
import availability_pb2_grpc


# gRPC Server Address
GRPC_SERVER = os.getenv(
    "GRPC_SERVER",
    "127.0.0.1:50051"
)


# Get available seats
def get_availability(resource_id):

    with grpc.insecure_channel(GRPC_SERVER) as channel:
        stub = availability_pb2_grpc.AvailabilityServiceStub(channel)

        response = stub.GetAvailability(
            availability_pb2.AvailabilityRequest(
                resource_id=resource_id
            ),
            timeout=5
        )

        return response.remaining_capacity


# Reserve seats
def reserve_seats(resource_id, seats, transaction_id):

    with grpc.insecure_channel(GRPC_SERVER) as channel:
        stub = availability_pb2_grpc.AvailabilityServiceStub(channel)

        response = stub.ReserveSeats(
            availability_pb2.ChangeSeatsRequest(
                resource_id=resource_id,
                seats=seats,
                transaction_id=str(transaction_id)
            ),
            timeout=5
        )

        return response.remaining_capacity


# Release seats
def release_seats(resource_id, seats, transaction_id):

    with grpc.insecure_channel(GRPC_SERVER) as channel:
        stub = availability_pb2_grpc.AvailabilityServiceStub(channel)

        response = stub.ReleaseSeats(
            availability_pb2.ChangeSeatsRequest(
                resource_id=resource_id,
                seats=seats,
                transaction_id=str(transaction_id)
            ),
            timeout=5
        )

        return response.remaining_capacity


# Adjust reserved seats
def adjust_seats(resource_id, old_seats, new_seats, transaction_id):

    with grpc.insecure_channel(GRPC_SERVER) as channel:
        stub = availability_pb2_grpc.AvailabilityServiceStub(channel)

        response = stub.AdjustSeats(
            availability_pb2.AdjustSeatsRequest(
                resource_id=resource_id,
                old_seats=old_seats,
                new_seats=new_seats,
                transaction_id=str(transaction_id)
            ),
            timeout=5
        )

        return response.remaining_capacity