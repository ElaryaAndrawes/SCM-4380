import grpc

from fastapi import FastAPI, HTTPException

from service_b.grpc_client import get_availability as grpc_get_availability


app = FastAPI(
    title="SCM-4380 Seat Capacity Service",
    description="Seat Availability REST API",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Service B is running",
        "service": "Seat Capacity",
        "status": "success"
    }


@app.get("/availability/{resource_id}")
def get_availability(resource_id: str):

    try:
        remaining = grpc_get_availability(resource_id)

    except grpc.RpcError as error:

        if error.code() == grpc.StatusCode.NOT_FOUND:
            raise HTTPException(
                status_code=404,
                detail="Resource not found"
            )

        raise HTTPException(
            status_code=503,
            detail="Capacity service unavailable"
        )

    return {
        "resource_id": resource_id,
        "remaining_capacity": remaining
    }