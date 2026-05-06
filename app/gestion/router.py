from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.gestion import schemas, crud
from app.db import get_db
from app.login.auth import get_current_user
from app.gestion.models import Laboratorio

router = APIRouter(prefix="/gestion/laboratorios", tags=["gestion"])

# --- VALIDACIÓN DE HARDWARE (SOLO ADMIN) ---
def _validar_admin_y_pc(db: Session, uuid_sistema: str, current_user):
    # 1. Verificación de Rol
    if current_user.rol != "admin":
        raise HTTPException(status_code=403, detail="Acceso denegado: Solo el administrador puede gestionar laboratorios.")
    
    # 2. Verificación de Hardware
    estacion = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == uuid_sistema).first()
    if not estacion:
        raise HTTPException(status_code=403, detail="Operación rechazada: Esta computadora no es un laboratorio autorizado.")
    
    return estacion

@router.post("/", response_model=schemas.LaboratorioOut)
def create_lab(lab: schemas.LaboratorioCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.rol != "admin":
        raise HTTPException(status_code=403, detail="Solo el administrador puede registrar laboratorios.")
    
    try:
        nuevo_lab = crud.create_laboratorio(db, lab)
        
        # Auto-asignación a todos los administradores
        from app.models import User
        admins = db.query(User).filter(User.rol == "admin").all()
        for admin in admins:
            ids = [int(x) for x in admin.laboratorio_ids.split(",") if x] if admin.laboratorio_ids else []
            if nuevo_lab.id not in ids:
                ids.append(nuevo_lab.id)
                admin.laboratorio_ids = ",".join(str(x) for x in ids)
        db.commit()
        return nuevo_lab
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/lista", response_model=list[schemas.LaboratorioOut])
def list_labs(peticion: schemas.SistemaPeticion, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    _validar_admin_y_pc(db, peticion.uuid_sistema, current_user)
    return crud.get_laboratorios(db)

@router.put("/{lab_id}", response_model=schemas.LaboratorioOut)
def update_lab(lab_id: int, lab: schemas.LaboratorioUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # Validamos que sea admin y que esté en una PC autorizada
    _validar_admin_y_pc(db, lab.uuid_sistema, current_user)
    
    # El crud.update_laboratorio se encarga de usar el ID de la URL
    db_lab = crud.update_laboratorio(db, lab_id, lab)
    if not db_lab:
        raise HTTPException(status_code=404, detail="Laboratorio no encontrado.")
    return db_lab

@router.post("/eliminar/{lab_id}")
def delete_lab(lab_id: int, peticion: schemas.SistemaPeticion, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # Validamos que sea admin y que esté en una PC autorizada
    _validar_admin_y_pc(db, peticion.uuid_sistema, current_user)
    
    db_lab = crud.delete_laboratorio(db, lab_id)
    if db_lab is None:
        raise HTTPException(status_code=404, detail="Laboratorio no encontrado.")
    return {"mensaje": "Laboratorio eliminado correctamente."}