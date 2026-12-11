
from contextlib import asynccontextmanager

from fastapi import FastAPI

from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR

from app.database import initialize_database

from api.routes.health import (
    router as health_router
)

from api.routes.scans import (
    router as scans_router
)

from api.routes.dashboard import (
    router as dashboard_router
)

from api.routes.reports import (
    router as reports_router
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
        "Multi-Agent Vulnerability "
        "Evidence Assessment Framework"
    ),

    version="1.0.0",

    lifespan=lifespan

)

app.include_router(health_router)

app.include_router(scans_router)

app.include_router(dashboard_router)

app.include_router(reports_router)

app.mount(

    "/static",

    StaticFiles(
        directory=str(BASE_DIR / "static")
    ),

    name="static"
)

@app.get("/", tags=["System"])
def root():

    return {

        "application": "CyberVision",

        "version": "1.0.0",

        "message": "CyberVision backend is running.",

        "dashboard": "/dashboard",

        "documentation": "/docs",

        "health": "/api/health",

        "execution": "offline-fixtures-only"

    }