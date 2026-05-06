from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.login.auth import get_current_user
from app import models
from app.gestion.models import Laboratorio
from app.gestion.schemas import SistemaPeticion
from app.login.schemas import UserOut

router = APIRouter(prefix="/gestion/usuarios", tags=["gestion"])

def _validar_estacion(db: Session, uuid_sistema: str, current_user):
    estacion = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == uuid_sistema).first()
    if not estacion:
        raise HTTPException(status_code=403, detail="Acceso denegado: Hardware no registrado.")
    return estacion

@router.put("/{user_id}/laboratorio/{lab_id}", response_model=UserOut)
def asignar_laboratorio(user_id: int, lab_id: int, peticion: SistemaPeticion, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    _validar_estacion(db, peticion.uuid_sistema, current_user)

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    
    if current_user.rol == "colaborador" and user.rol != "alumno":
        raise HTTPException(status_code=403, detail="Un colaborador solo puede asignar laboratorio a alumnos.")
    
    # Si es colaborador, solo puede asignar EL laboratorio donde está físicamente
    if current_user.rol == "colaborador":
        estacion = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == peticion.uuid_sistema).first()
        if lab_id != estacion.id:
            raise HTTPException(status_code=403, detail="Solo puedes asignar alumnos a este laboratorio.")

    # Lógica de asignación
    if user.rol == "colaborador":
        ids = [int(x) for x in user.laboratorio_ids.split(",") if x] if user.laboratorio_ids else []
        if lab_id in ids:
            raise HTTPException(status_code=400, detail="El laboratorio ya está asignado a este usuario")
        if len(ids) >= 2:
            raise HTTPException(status_code=400, detail="Un colaborador solo puede tener hasta 2 laboratorios")
        ids.append(lab_id)
        user.laboratorio_ids = ",".join(str(x) for x in ids)
    else:
        user.laboratorio_ids = str(lab_id)
    
    db.commit()
    db.refresh(user)

    # --- CORRECCIÓN: Convertir a lista y buscar nombres para que FastAPI (UserOut) no falle ---
    ids_raw = user.laboratorio_ids
    if isinstance(ids_raw, str):
        ids_lista = [int(x) for x in ids_raw.split(",") if x]
    elif isinstance(ids_raw, list):
        ids_lista = ids_raw
    else:
        ids_lista = []
        
    user.laboratorio_ids = ids_lista
    if ids_lista:
        labs = db.query(Laboratorio).filter(Laboratorio.id.in_(ids_lista)).all()
        user.laboratorio_nombres = [l.nombre for l in labs]
    else:
        user.laboratorio_nombres = []
        
    return user