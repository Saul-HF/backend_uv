from fastapi import APIRouter, Depends, Query, HTTPException
from typing import List, Optional
from sqlalchemy.orm import Session
from app.db import get_db
from app.horario import crud
from app.horario.schemas import HorarioCreate, HorarioUpdate, HorarioOut, RegistroHorarioOut, EntradaSalidaCreate
from app.models import User
from app.login.auth import get_current_user

router = APIRouter(prefix="/horario", tags=["horario"])

@router.get("/", response_model=List[HorarioOut])
def listar_horarios(
    usuario_id: Optional[int] = Query(None, description="Filtrar por usuario"),
    laboratorio_id: Optional[int] = Query(None, description="Filtrar por laboratorio"),
    dia: Optional[str] = Query(None, description="Filtrar por día (ej: Lunes)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.rol == "colaborador":
        if not current_user.laboratorio_ids:
            return []
        labs = [int(l.strip()) for l in current_user.laboratorio_ids.split(",") if l.strip()]
        if laboratorio_id is not None and laboratorio_id not in labs:
            return []
        horarios = []
        for lab in labs:
            if laboratorio_id is None or laboratorio_id == lab:
                horarios += crud.obtener_horarios(db, usuario_id=usuario_id, laboratorio_id=lab, dia=dia)
        return horarios
    return crud.obtener_horarios(db, usuario_id=usuario_id, laboratorio_id=laboratorio_id, dia=dia)

@router.post("/asignar", response_model=HorarioOut)
def asignar_horario(
    data: HorarioCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return crud.crear_horario(
        db=db,
        usuario_id=data.usuario_id,
        laboratorio_id=data.laboratorio_id,
        dia=data.dia,
        hora_inicio=data.hora_inicio,
        hora_fin=data.hora_fin,
        current_user=current_user
    )

@router.put("/modificar/{horario_id}", response_model=HorarioOut)
def modificar_horario(
    horario_id: int,
    data: HorarioUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return crud.modificar_horario(
        db=db,
        horario_id=horario_id,
        laboratorio_id=data.laboratorio_id,
        dia=data.dia,
        hora_inicio=data.hora_inicio,
        hora_fin=data.hora_fin,
        current_user=current_user
    )

@router.delete("/eliminar/{horario_id}", response_model=None)
def eliminar_horario(
    horario_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = crud.eliminar_horario(db, horario_id, current_user)
    return result

@router.get("/registros", response_model=List[RegistroHorarioOut])
def listar_registros(
    laboratorio_id: Optional[int] = Query(None, description="Filtrar por laboratorio"),
    usuario_id: Optional[int] = Query(None, description="Filtrar por usuario"),
    fecha: Optional[str] = Query(None, description="Filtrar por fecha YYYY-MM-DD"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.rol == "colaborador":
        if not current_user.laboratorio_ids:
            return []
        labs = [int(l.strip()) for l in current_user.laboratorio_ids.split(",") if l.strip()]
        if laboratorio_id is not None and laboratorio_id not in labs:
            return []
        resultados = []
        for lab in labs:
            if laboratorio_id is None or laboratorio_id == lab:
                resultados += crud.obtener_registros(db, laboratorio_id=lab, usuario_id=usuario_id, fecha=fecha)
        return resultados
    return crud.obtener_registros(db, laboratorio_id=laboratorio_id, usuario_id=usuario_id, fecha=fecha)

@router.get("/{horario_id}", response_model=HorarioOut)
def obtener_horario(
    horario_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    horario = crud.obtener_horario_por_id(db, horario_id)
    if current_user.rol == "colaborador":
        if not current_user.laboratorio_ids:
            raise HTTPException(status_code=403, detail="No tienes acceso a este horario")
        labs = [int(l.strip()) for l in current_user.laboratorio_ids.split(",") if l.strip()]
        if horario.laboratorio_id not in labs:
            raise HTTPException(status_code=403, detail="No tienes acceso a este horario")
    return horario


# ─────────────────────────────────────────────────────────────────────────────
# ENTRADA / SALIDA (con autenticación — admin y colaboradores)
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/entrada", response_model=RegistroHorarioOut, status_code=201)
def registrar_entrada(
    data: EntradaSalidaCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.gestion.models import Laboratorio

    if current_user.rol not in ["admin", "colaborador"]:
        raise HTTPException(status_code=403, detail="No tienes permisos para registrar entradas")

    if not data.uuid_sistema:
        raise HTTPException(status_code=400, detail="El UUID de la computadora es requerido")
        
    lab = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == data.uuid_sistema).first()
    if not lab:
        raise HTTPException(status_code=404, detail="Esta computadora no está registrada como laboratorio")

    if current_user.rol == "colaborador":
        if not current_user.laboratorio_ids:
            raise HTTPException(status_code=403, detail="No tienes laboratorio asignado")
        labs = [int(l.strip()) for l in current_user.laboratorio_ids.split(",") if l.strip()]
        if lab.id not in labs:
            raise HTTPException(status_code=403, detail="No tienes acceso a este laboratorio")

    return crud.registrar_entrada(db, matricula=data.matricula, laboratorio_id=lab.id)


@router.post("/salida", response_model=RegistroHorarioOut, status_code=201)
def registrar_salida(
    data: EntradaSalidaCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.gestion.models import Laboratorio

    if current_user.rol not in ["admin", "colaborador"]:
        raise HTTPException(status_code=403, detail="No tienes permisos para registrar salidas")

    if not data.uuid_sistema:
        raise HTTPException(status_code=400, detail="El UUID de la computadora es requerido")
        
    lab = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == data.uuid_sistema).first()
    if not lab:
        raise HTTPException(status_code=404, detail="Esta computadora no está registrada como laboratorio")

    if current_user.rol == "colaborador":
        if not current_user.laboratorio_ids:
            raise HTTPException(status_code=403, detail="No tienes laboratorio asignado")
        labs = [int(l.strip()) for l in current_user.laboratorio_ids.split(",") if l.strip()]
        if lab.id not in labs:
            raise HTTPException(status_code=403, detail="No tienes acceso a este laboratorio")

    return crud.registrar_salida(db, matricula=data.matricula, laboratorio_id=lab.id)