from fastapi import APIRouter

from app.api.v1.skills import router as skills_router
from app.api.v1.reports import router as reports_router
from app.api.v1.seed import router as seed_router
from app.api.v1.demo import router as demo_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(skills_router)
api_router.include_router(reports_router)
api_router.include_router(seed_router)
api_router.include_router(demo_router)
