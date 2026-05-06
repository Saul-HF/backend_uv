from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.prestamo import schemas, crud
from app.db import get_db

router = APIRouter(prefix="/acceso-rapido/prestamos", tags=["acceso-rapido-prestamos"])

# ─── Helper: obtener laboratorio por UUID (sin autenticación) ─────────────────
def _get_lab_por_uuid(db: Session, uuid_sistema: str):
    """Detecta el laboratorio por UUID del sistema recibido en el JSON."""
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
    return lab

# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 1 — Público: Registrar un préstamo (Acceso Rápido)
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/", response_model=schemas.PrestamoOut, status_code=201)
def registrar_prestamo_publico(
    prestamo: schemas.PrestamoCreate,
    db: Session = Depends(get_db),
):
    """
    Endpoint público (sin autenticación) — Acceso Rápido.
    Registra un préstamo en el laboratorio detectado por el UUID enviado.
    El status se establece en 'enable' al crear.
    """
    lab = _get_lab_por_uuid(db, prestamo.uuid_sistema)
    return crud.create_prestamo(db, prestamo, lab.id)

# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 2 — Público: Visualizar préstamos del laboratorio (Acceso Rápido)
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/ver-lista", response_model=list[schemas.PrestamoOut])
def listar_prestamos_publico(
    request: schemas.UuidRequest,
    db: Session = Depends(get_db),
):
    """
    Endpoint público (sin autenticación) — Acceso Rápido.
    Detecta automáticamente el laboratorio por UUID enviado en el body y devuelve sus préstamos.
    """
    lab = _get_lab_por_uuid(db, request.uuid_sistema)
    return crud.get_prestamos_by_lab(db, lab.id)

# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 3 — Público: Registrar devolución de un préstamo (Acceso Rápido)
# ─────────────────────────────────────────────────────────────────────────────
@router.put("/devolucion/", response_model=schemas.PrestamoOut)
def registrar_devolucion_publico(
    devolucion: schemas.DevolucionIn,
    db: Session = Depends(get_db),
):
    """
    Endpoint público (sin autenticación) — Acceso Rápido.
    Recibe la matrícula y el UUID. Cambia status a 'disable'.
    """
    lab = _get_lab_por_uuid(db, devolucion.uuid_sistema)
    prestamo = crud.registrar_devolucion(db, devolucion.matricula, lab.id)
    if not prestamo:
        raise HTTPException(
            status_code=404,
            detail=f"No se encontró un préstamo activo para la matrícula '{devolucion.matricula}' en este laboratorio",
        )
    return prestamo