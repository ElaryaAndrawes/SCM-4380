from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="SCM-4380 Seat Capacity Service",
    version="1.0.0"
)

INITIAL_CAPACITIES = {
    "4380-R1": 4400,
    "4380-R2": 4405,
    "4380-R3": 4410
}

capacities = INITIAL_CAPACITIES.copy()


@app.get("/")
def home():
    return {
        "message": "Service B is running",
        "service": "Seat Capacity"
    }


@app.get("/availability/{resource_id}")
def get_availability(resource_id: str):

    if resource_id not in capacities:
        raise HTTPException(
            status_code=404,
            detail="Resource not found"
        )

    return {
        "resource_id": resource_id,
        "remaining_capacity": capacities[resource_id]
    }