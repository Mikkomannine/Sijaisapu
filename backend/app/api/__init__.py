from fastapi import APIRouter

from app.api import absences, demo, schedule, system

api_router = APIRouter(prefix="/api")
api_router.include_router(system.router)
api_router.include_router(demo.router)
api_router.include_router(schedule.router)
api_router.include_router(absences.router)
