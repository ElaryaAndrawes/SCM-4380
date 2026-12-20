import grpc
from concurrent import futures
from threading import Lock

import availability_pb2
import availability_pb2_grpc


INITIAL_CAPACITIES = {
    "4380-R1": 4400,
    "4380-R2": 4405,
    "4380-R3": 4410
}

capacities = INITIAL_CAPACITIES.copy()
reservations = {}
lock = Lock()


class AvailabilityService(
    availability_pb2_grpc.AvailabilityServiceServicer
):

    def GetAvailability(self, request, context):
        with lock:
            if request.resource_id not in capacities:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Resource not found"
                )

            return availability_pb2.AvailabilityResponse(
                resource_id=request.resource_id,
                remaining_capacity=capacities[request.resource_id]
            )

    def ReserveSeats(self, request, context):
        with lock:
            if request.resource_id not in capacities:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Resource not found"
                )

            if request.seats <= 0 or not request.transaction_id:
                context.abort(
                    grpc.StatusCode.INVALID_ARGUMENT,
                    "Invalid reservation"
                )

            if request.transaction_id in reservations:
                context.abort(
                    grpc.StatusCode.ALREADY_EXISTS,
                    "Transaction already reserved"
                )

            if capacities[request.resource_id] < request.seats:
                context.abort(
                    grpc.StatusCode.RESOURCE_EXHAUSTED,
                    "Insufficient capacity"
                )

            capacities[request.resource_id] -= request.seats

            reservations[request.transaction_id] = {
                "resource_id": request.resource_id,
                "seats": request.seats
            }

            return availability_pb2.AvailabilityResponse(
                resource_id=request.resource_id,
                remaining_capacity=capacities[request.resource_id]
            )

    def ReleaseSeats(self, request, context):
        with lock:
            reservation = reservations.get(request.transaction_id)

            if reservation is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Reservation not found or already released"
                )

            if (
                reservation["resource_id"] != request.resource_id
                or reservation["seats"] != request.seats
            ):
                context.abort(
                    grpc.StatusCode.INVALID_ARGUMENT,
                    "Reservation details do not match"
                )

            capacities[request.resource_id] += request.seats
            del reservations[request.transaction_id]

            return availability_pb2.AvailabilityResponse(
                resource_id=request.resource_id,
                remaining_capacity=capacities[request.resource_id]
            )

    def AdjustSeats(self, request, context):
        with lock:
            reservation = reservations.get(request.transaction_id)

            if reservation is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Reservation not found"
                )

            if (
                reservation["resource_id"] != request.resource_id
                or reservation["seats"] != request.old_seats
                or request.new_seats <= 0
            ):
                context.abort(
                    grpc.StatusCode.INVALID_ARGUMENT,
                    "Invalid adjustment"
                )

            difference = request.new_seats - request.old_seats

            if difference > capacities[request.resource_id]:
                context.abort(
                    grpc.StatusCode.RESOURCE_EXHAUSTED,
                    "Insufficient capacity"
                )

            capacities[request.resource_id] -= difference
            reservation["seats"] = request.new_seats

            return availability_pb2.AvailabilityResponse(
                resource_id=request.resource_id,
                remaining_capacity=capacities[request.resource_id]
            )


def serve():
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    availability_pb2_grpc.add_AvailabilityServiceServicer_to_server(
        AvailabilityService(),
        server
    )

    # Listen on all container network interfaces
    server.add_insecure_port("0.0.0.0:50051")

    server.start()

    print("gRPC Server running on port 50051")

    server.wait_for_termination()


if __name__ == "__main__":
    serve()