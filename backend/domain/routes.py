from fastapi import APIRouter

from domain import tank_routes,tray_routes

router=APIRouter()
router.include_router(tank_routes.router)
router.include_router(tray_routes.router)
