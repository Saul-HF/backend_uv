from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.dashboard import schemas, crud, models
from app.db import get_db
from app.login.auth import get_current_user

router = APIRouter(tags=["dashboard"])


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT — Público: Enviar petición a un laboratorio
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/public/peticiones/", response_model=schemas.PeticionOut, status_code=201)
def create_peticion(
    peticion: schemas.PeticionCreate,
    db: Session = Depends(get_db),
):
    """
    Endpoint público (sin autenticación).
    Recibe correo, asunto, mensaje y laboratorio_id.
    Guarda la petición en la base de datos con status 'enable'.
    """
    from app.gestion.crud import get_laboratorio
    lab = get_laboratorio(db, peticion.laboratorio_id)
    if not lab:
        raise HTTPException(status_code=404, detail="Laboratorio no encontrado")
    return crud.create_peticion(db, peticion)


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT — Público: Listar peticiones activas (lectura desde la web)
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/public/peticiones/", response_model=list[schemas.PeticionOut])
def list_public_peticiones(db: Session = Depends(get_db)):
    return db.query(models.Peticion).filter(models.Peticion.status == "enable").all()


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT — Protegido: Listar peticiones del laboratorio detectado por UUID
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/peticiones/", response_model=list[schemas.PeticionOut])
def list_peticiones(
    request: schemas.UuidRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Endpoint protegido (requiere autenticación).
    - Identifica el laboratorio correspondiente desde el UUID.
    - Verifica que el usuario tenga ese laboratorio asignado.
    - Si lo tiene → devuelve sus peticiones activas (status 'enable').
    - Si no lo tiene → 403.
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

    if current_user.rol != "admin":
        ids_asignados = []
        if current_user.laboratorio_ids:
            ids_asignados = [int(x) for x in current_user.laboratorio_ids.split(",") if x]
        if lab.id not in ids_asignados:
            raise HTTPException(
                status_code=403,
                detail=f"No tienes acceso a las peticiones del laboratorio '{lab.nombre}'",
            )

    return crud.get_peticiones_by_lab(db, lab.id)


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT — Cambiar status de petición (para la "X" del dashboard)
# ─────────────────────────────────────────────────────────────────────────────
@router.patch("/peticiones/{peticion_id}/status", response_model=schemas.PeticionOut)
def update_peticion_status(
    peticion_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    peticion = db.query(models.Peticion).filter(models.Peticion.id == peticion_id).first()
    if not peticion:
        raise HTTPException(status_code=404, detail="No encontrada")
    peticion.status = payload.get("status", "disable")
    db.commit()
    db.refresh(peticion)
    return peticion