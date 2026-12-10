
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import initialize_database

from api.routes.health import (
    router as health_router
)

from api.routes.scans import (
    router as scans_router
)

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database()

    print(
        "CyberVision API initialized successfully."
    )

    yield

    print(
        "CyberVision API stopped."
    )

app = FastAPI(

    title="CyberVision API",

    description=(
        "Rules Before Reasoning: "
        "A hybrid multi-agent framework "
        "for defensive vulnerability "
        "evidence assessment."
    ),

    version="0.9.0",

    lifespan=lifespan

)

app.include_router(
    health_router
)

app.include_router(
    scans_router
)

@app.get(
    "/",
    tags=["System"]
)
def root():

    return {

        "application": "CyberVision",

        "version": "0.9.0",

        "message": (
            "CyberVision backend is running."
        ),

        "documentation": "/docs",

        "health": "/api/health",

        "execution": "offline-fixtures-only"

    }