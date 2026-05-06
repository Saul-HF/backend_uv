from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.prestamo import schemas, crud
from app.db import get_db
from app.login.auth import get_current_user

router = APIRouter(prefix="/prestamos", tags=["prestamos"])

# ─── Helper: obtener laboratorio por UUID y verificar acceso del usuario ──────
def _get_lab_verificado(db: Session, current_user, uuid_sistema: str):
    """
    Detecta el laboratorio por UUID recibido en el JSON.
    Si el usuario no es admin, verifica que tenga ese laboratorio asignado.
    Retorna el objeto Laboratorio o lanza HTTPException.
    """
    from app.gestion.models import Laboratorio

    if not uuid_sistema:
        raise HTTPException(
            status_code=400,
            detail="El UUID de la computadora es requerido en la petición",
        )

    lab = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == uuid_sistema).first()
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
                detail=f"No tienes acceso a los préstamos del laboratorio '{lab.nombre}'",
            )

    return lab

# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 1 — Protegido: Registrar un préstamo
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/", response_model=schemas.PrestamoOut, status_code=201)
def registrar_prestamo(
    prestamo: schemas.PrestamoCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Endpoint protegido (requiere autenticación) — Colaboradores y Admins.
    Registra un préstamo en el laboratorio detectado por el UUID enviado.
    """
    lab = _get_lab_verificado(db, current_user, prestamo.uuid_sistema)
    return crud.create_prestamo(db, prestamo, lab.id)

# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 2 — Protegido: Visualizar préstamos del laboratorio
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/lista", response_model=list[schemas.PrestamoOut])
def listar_prestamos(
    request: schemas.UuidRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Endpoint protegido (requiere autenticación) — Colaboradores y Admins.
    Detecta automáticamente el laboratorio por UUID enviado y devuelve sus préstamos.
    """
    lab = _get_lab_verificado(db, current_user, request.uuid_sistema)
    return crud.get_prestamos_by_lab(db, lab.id)

# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 3 — Protegido: Registrar devolución de un préstamo
# ─────────────────────────────────────────────────────────────────────────────
@router.put("/devolucion/", response_model=schemas.PrestamoOut)
def registrar_devolucion(
    devolucion: schemas.DevolucionIn,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Endpoint protegido (requiere autenticación) — Colaboradores y Admins.
    Recibe la matrícula y UUID. Cambia su status a 'disable'.
    """
    lab = _get_lab_verificado(db, current_user, devolucion.uuid_sistema)
    prestamo = crud.registrar_devolucion(db, devolucion.matricula, lab.id)
    if not prestamo:
        raise HTTPException(
            status_code=404,
            detail=f"No se encontró un préstamo activo para la matrícula '{devolucion.matricula}' en este laboratorio",
        )
    return prestamo