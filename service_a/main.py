import uuid
import grpc

from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from service_a.soap_service import router as soap_router
from service_a.websocket_service import (
    router as websocket_router,
    notify_subscribers
)

from service_a.grpc_client import (
    get_availability,
    reserve_seats,
    release_seats,
    adjust_seats
)

from service_a.security import (
    verify_token,
    require_admin
)


# ==========================================
# FastAPI Application
# ==========================================

app = FastAPI(
    title="SCM-4380 Training Management System",
    description="Enrolment Service REST API",
    version="1.0.0"
)

app.include_router(soap_router)

app.add_api_websocket_route(
    "/ws",
    websocket_router.routes[0].endpoint
)


# ==========================================
# Data Model
# ==========================================

class Enrolment(BaseModel):
    team_name: str = Field(min_length=1)
    course_id: str = Field(min_length=1)
    seats: int = Field(ge=1, le=5)


enrolments = {}


# ==========================================
# Home
# ==========================================

@app.get("/")
def home():
    return {
        "message": "SCM-4380 Enrolment Service is running",
        "service": "Service A",
        "status": "success"
    }


# ==========================================
# POST - Create Enrolment
# ==========================================

@app.post("/enrolments", status_code=201)
async def create_enrolment(
    enrolment: Enrolment,
    user=Depends(verify_token)
):

    for existing in enrolments.values():
        if (
            existing["team_name"] == enrolment.team_name
            and existing["course_id"] == enrolment.course_id
        ):
            raise HTTPException(
                status_code=409,
                detail="Team already enrolled in this course"
            )

    enrolment_id = str(uuid.uuid4())

    try:
        remaining = await run_in_threadpool(
            reserve_seats,
            enrolment.course_id,
            enrolment.seats,
            enrolment_id
        )

    except grpc.RpcError as error:
        if error.code() == grpc.StatusCode.NOT_FOUND:
            raise HTTPException(
                status_code=404,
                detail="Course not found"
            )

        if error.code() == grpc.StatusCode.RESOURCE_EXHAUSTED:
            raise HTTPException(
                status_code=409,
                detail="Not enough seats available"
            )

        raise HTTPException(
            status_code=503,
            detail="Capacity service unavailable or reservation failed"
        )

    new_enrolment = {
        "id": enrolment_id,
        "team_name": enrolment.team_name,
        "course_id": enrolment.course_id,
        "seats": enrolment.seats
    }

    enrolments[enrolment_id] = new_enrolment

    try:
        await notify_subscribers(
            transaction_id=enrolment_id,
            resource_id=enrolment.course_id,
            event_type="created",
            remaining_capacity=remaining
        )
    except Exception as error:
        print("WebSocket notification failed:", error)

    return new_enrolment


# ==========================================
# GET - List Enrolments
# ==========================================

@app.get("/enrolments")
def list_enrolments(user=Depends(verify_token)):
    return list(enrolments.values())


# ==========================================
# GET - Enrolment by ID
# ==========================================

@app.get("/enrolments/{enrolment_id}")
def get_enrolment(
    enrolment_id: str,
    user=Depends(verify_token)
):

    if enrolment_id not in enrolments:
        raise HTTPException(
            status_code=404,
            detail="Enrolment not found"
        )

    return enrolments[enrolment_id]


# ==========================================
# PUT - Update Enrolment
# ==========================================

@app.put("/enrolments/{enrolment_id}")
async def update_enrolment(
    enrolment_id: str,
    enrolment: Enrolment,
    user=Depends(require_admin)
):

    if enrolment_id not in enrolments:
        raise HTTPException(
            status_code=404,
            detail="Enrolment not found"
        )

    old_enrolment = enrolments[enrolment_id]

    for existing_id, existing in enrolments.items():
        if existing_id != enrolment_id:
            if (
                existing["team_name"] == enrolment.team_name
                and existing["course_id"] == enrolment.course_id
            ):
                raise HTTPException(
                    status_code=409,
                    detail="Team already enrolled in this course"
                )

    if enrolment.course_id != old_enrolment["course_id"]:
        raise HTTPException(
            status_code=400,
            detail="Changing course is not supported yet"
        )

    try:
        remaining = await run_in_threadpool(
            adjust_seats,
            enrolment.course_id,
            old_enrolment["seats"],
            enrolment.seats,
            enrolment_id
        )

    except grpc.RpcError as error:
        if error.code() == grpc.StatusCode.RESOURCE_EXHAUSTED:
            raise HTTPException(
                status_code=409,
                detail="Not enough seats available"
            )

        raise HTTPException(
            status_code=503,
            detail="Capacity adjustment failed"
        )

    updated_enrolment = {
        "id": enrolment_id,
        "team_name": enrolment.team_name,
        "course_id": enrolment.course_id,
        "seats": enrolment.seats
    }

    enrolments[enrolment_id] = updated_enrolment

    try:
        await notify_subscribers(
            transaction_id=enrolment_id,
            resource_id=enrolment.course_id,
            event_type="updated",
            remaining_capacity=remaining
        )
    except Exception as error:
        print("WebSocket notification failed:", error)

    return updated_enrolment


# ==========================================
# DELETE - Cancel Enrolment
# ==========================================

@app.delete("/enrolments/{enrolment_id}")
async def delete_enrolment(
    enrolment_id: str,
    user=Depends(require_admin)
):

    if enrolment_id not in enrolments:
        raise HTTPException(
            status_code=404,
            detail="Enrolment not found"
        )

    existing = enrolments[enrolment_id]

    try:
        remaining = await run_in_threadpool(
            release_seats,
            existing["course_id"],
            existing["seats"],
            enrolment_id
        )

    except grpc.RpcError:
        raise HTTPException(
            status_code=503,
            detail="Capacity release failed"
        )

    deleted_enrolment = enrolments.pop(enrolment_id)

    try:
        await notify_subscribers(
            transaction_id=enrolment_id,
            resource_id=existing["course_id"],
            event_type="deleted",
            remaining_capacity=remaining
        )
    except Exception as error:
        print("WebSocket notification failed:", error)

    return {
        "message": "Enrolment deleted successfully",
        "deleted_enrolment": deleted_enrolment
    }


# ==========================================
# SOAP WSDL
# ==========================================

@app.get("/soap")
def get_wsdl():
    return FileResponse(
        "availability.wsdl",
        media_type="text/xml"
    )