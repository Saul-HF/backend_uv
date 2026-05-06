from fastapi import FastAPI
from app.login import router as login_router
from app.dashboard import acceso_rapido_router
from app.db import init_db

from app.gestion import router as gestion_lab_router
from app.gestion import usuarios_router
from app.gestion import usuarios_admin_router
from app.gestion import public_router as gestion_public_router
from app.inventario import router as inventario_router
from app.dashboard import router as dashboard_router
from app.prestamo import router as prestamo_router

from app.horario import router as horario_router
from app.horario import acceso_rapido_router as horario_acceso_rapido_router
from app.prestamo import acceso_rapido_router as prestamo_acceso_rapido_router

from app.notificaciones import router as notificaciones_router
from app.notificaciones.scheduler import iniciar_scheduler

app = FastAPI(title="SGILA API")

app.include_router(login_router.router)
app.include_router(gestion_lab_router.router)
app.include_router(usuarios_router.router)
app.include_router(usuarios_admin_router.router)
app.include_router(inventario_router.router)
app.include_router(gestion_public_router.router)
app.include_router(dashboard_router.router)
app.include_router(acceso_rapido_router.router)
app.include_router(prestamo_router.router)

app.include_router(horario_router.router)
app.include_router(horario_acceso_rapido_router.router)
app.include_router(prestamo_acceso_rapido_router.router)

app.include_router(notificaciones_router.router)


@app.on_event("startup")
def on_startup():
    init_db()
    iniciar_scheduler()


@app.get("/")
def root():
    return {"message": "SGILA API: running"}
