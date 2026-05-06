from fastapi import APIRouter, Depends, Query, HTTPException
from typing import List, Optional
from sqlalchemy.orm import Session
from app.db import get_db
from app.horario import crud
from app.horario.schemas import EntradaSalidaCreate, RegistroHorarioOut, HorarioOut, UuidRequest
from app.models import User

router = APIRouter(prefix="/acceso-rapido/horario", tags=["acceso-rapido-horario"])

# ─── Helper: detectar laboratorio por UUID (recibido del Frontend) ─────────────
def _get_lab_por_uuid(db: Session, uuid_sistema: str):
    from app.gestion.models import Laboratorio
    
    if not uuid_sistema:
        raise HTTPException(
            status_code=400,
            detail="El UUID de la computadora es requerido"
        )
        
    lab = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == uuid_sistema).first()
    if not lab:
        raise HTTPException(
            status_code=404,
            detail="Esta computadora no está registrada como laboratorio"
        )
    return lab


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 1 — Registrar Entrada
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/entrada", response_model=RegistroHorarioOut, status_code=201)
def registrar_entrada(
    data: EntradaSalidaCreate,
    db: Session = Depends(get_db),
):
    """
    Registra la entrada de un alumno o colaborador según su horario del día.
    Detecta el laboratorio automáticamente por UUID enviado en el JSON.
    """
    lab = _get_lab_por_uuid(db, data.uuid_sistema)
    return crud.registrar_entrada(db, matricula=data.matricula, laboratorio_id=lab.id)


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 2 — Registrar Salida
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/salida", response_model=RegistroHorarioOut, status_code=201)
def registrar_salida(
    data: EntradaSalidaCreate,
    db: Session = Depends(get_db),
):
    """
    Registra la salida de un alumno o colaborador.
    Detecta el laboratorio automáticamente por UUID enviado en el JSON.
    """
    lab = _get_lab_por_uuid(db, data.uuid_sistema)
    return crud.registrar_salida(db, matricula=data.matricula, laboratorio_id=lab.id)


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT 3 — Ver horarios del laboratorio (Acceso Rápido)
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/horarios", response_model=List[HorarioOut])
def listar_horarios_publico(
    request: UuidRequest,
    dia: Optional[str] = Query(None, description="Filtrar por día (ej: Lunes)"),
    db: Session = Depends(get_db),
):
    """
    Lista los horarios del laboratorio de esta computadora (mediante UUID del JSON).
    Sin autenticación — Acceso Rápido.
    Puede filtrar por día.
    """
    lab = _get_lab_por_uuid(db, request.uuid_sistema)
    horarios = crud.obtener_horarios(db, laboratorio_id=lab.id, dia=dia)

    user_ids = list({h.usuario_id for h in horarios})
    usuarios = {u.id: u for u in db.query(User).filter(User.id.in_(user_ids)).all()}

    result = []
    for h in horarios:
        u = usuarios.get(h.usuario_id)
        nombre_completo = (
            f"{u.nombre} {u.apellido_p} {u.apellido_m or ''}".strip() if u else None
        )
        result.append(HorarioOut(
            id=h.id,
            usuario_id=h.usuario_id,
            laboratorio_id=h.laboratorio_id,
            dia=h.dia,
            hora_inicio=h.hora_inicio,
            hora_fin=h.hora_fin,
            creado_en=h.creado_en,
            nombre_completo=nombre_completo,
        ))
    return result