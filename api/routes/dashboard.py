from fastapi import APIRouter
from fastapi.responses import FileResponse
from app.config import BASE_DIR

router = APIRouter(
    tags=["Dashboard"]
)

@router.get(
    "/dashboard",
    include_in_schema=False
)
def dashboard():
    return FileResponse(
        BASE_DIR / "templates" / "dashboard.html",
        media_type="text/html"
    )