from fastapi import APIRouter

from app.api import demo, schedule, system

api_router = APIRouter(prefix="/api")
api_router.include_router(system.router)
api_router.include_router(demo.router)
api_router.include_router(schedule.router)
