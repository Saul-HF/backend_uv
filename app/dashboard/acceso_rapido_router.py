from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.dashboard import schemas as dashboard_schemas
from app.dashboard import crud as dashboard_crud

router = APIRouter(prefix="/acceso-rapido", tags=["acceso-rapido"])


@router.post("/peticiones/", response_model=list[dashboard_schemas.PeticionOut])
def acceso_rapido_peticiones(
    request: dashboard_schemas.UuidRequest,
    db: Session = Depends(get_db),
):
    """
    Endpoint público (sin autenticación) — Acceso Rápido.
    Detecta el UUID del JSON.
    Identifica el laboratorio correspondiente y devuelve sus peticiones activas.
    Si la computadora no está registrada como laboratorio, retorna 404.
    """
    from app.gestion.models import Laboratorio

    if not request.uuid_sistema:
        raise HTTPException(
            status_code=400,
            detail="El UUID de la computadora es requerido en el body",
        )

    lab = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == request.uuid_sistema).first()
    if not lab:
        raise HTTPException(
            status_code=404,
            detail="Esta computadora no está registrada como laboratorio",
        )

    return dashboard_crud.get_peticiones_by_lab(db, lab.id)