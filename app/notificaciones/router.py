from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.login.auth import get_current_user
from app.notificaciones import crud, schemas

router = APIRouter(prefix="/admin/avisos", tags=["notificaciones"])


def _verificar_admin(current_user):
    if current_user.rol != "admin":
        raise HTTPException(status_code=403, detail="Solo el admin puede enviar avisos")


# ─────────────────────────────────────────────
# POST /admin/avisos/laboratorio
# ─────────────────────────────────────────────

@router.post(
    "/laboratorio",
    summary="Enviar aviso a un laboratorio (aparece en su dashboard)",
    status_code=201,
)
def aviso_laboratorio(
    datos: schemas.AvisoLaboratorioCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    _verificar_admin(current_user)

    if not datos.laboratorio_id and not datos.laboratorio_nombre:
        raise HTTPException(
            status_code=400,
            detail="Debes proporcionar laboratorio_id o laboratorio_nombre"
        )

    try:
        aviso = crud.crear_aviso_laboratorio(db, datos, remitente_id=current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {
        "mensaje": "Aviso enviado al laboratorio correctamente",
        "aviso_id": aviso.id,
        "laboratorio": aviso.laboratorio_nombre,
    }


# ─────────────────────────────────────────────
# POST /admin/avisos/laboratorios/todos
# ─────────────────────────────────────────────

@router.post(
    "/laboratorios/todos",
    summary="Enviar aviso a TODOS los laboratorios (aparece en cada dashboard)",
    status_code=201,
)
def aviso_todos_laboratorios(
    datos: schemas.AvisoTodosLaboratoriosCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    _verificar_admin(current_user)

    try:
        resultado = crud.crear_aviso_todos_laboratorios(db, datos, remitente_id=current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {
        "mensaje": "Aviso enviado a todos los laboratorios correctamente",
        **resultado,
    }


# ─────────────────────────────────────────────
# POST /admin/avisos/usuarios
# ─────────────────────────────────────────────

@router.post(
    "/usuarios",
    summary="Enviar correo a usuarios filtrados por rol",
    status_code=201,
)
def aviso_usuarios(
    datos: schemas.AvisoUsuariosCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    _verificar_admin(current_user)

    # Validar tipo_destinatario si fue enviado
    if datos.tipo_destinatario and datos.tipo_destinatario not in ("admin", "colaborador", "alumno", "todos"):
        raise HTTPException(
            status_code=400,
            detail="tipo_destinatario debe ser: admin | colaborador | alumno | todos"
        )


    try:
        resultado = crud.crear_aviso_usuarios(db, datos, remitente_id=current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {
        "mensaje": "Aviso procesado",
        **resultado,
    }


# ─────────────────────────────────────────────
# GET /admin/avisos/
# ─────────────────────────────────────────────

@router.get(
    "/",
    response_model=list[schemas.AvisoOut],
    summary="Historial de avisos enviados por el admin",
)
def historial_avisos(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    _verificar_admin(current_user)
    return crud.obtener_avisos(db, remitente_id=current_user.id)
