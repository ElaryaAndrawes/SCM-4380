import os
import grpc

import availability_pb2
import availability_pb2_grpc


GRPC_SERVER = os.getenv(
    "GRPC_SERVER",
    "127.0.0.1:50051"
)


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
    