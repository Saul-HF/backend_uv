import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.gestion.models import Laboratorio
from app.login.auth import get_current_user
from app.inventario import crud
from app.inventario.schemas import InventarioItemCreate, InventarioItemUpdate, InventarioItemOut, SistemaPeticion

router = APIRouter(prefix="/inventario", tags=["inventario"])

# --- FUNCIONES DE SEGURIDAD GELSOFT ---
def _validar_estacion(db: Session, uuid_sistema: str):
    estacion = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == uuid_sistema).first()
    if not estacion:
        raise HTTPException(status_code=403, detail="Operación rechazada: Estación no autorizada por GELSOFT.")
    return estacion

def _obtener_labs_permitidos(current_user):
    """Devuelve 'ALL' si es admin, o una lista de IDs permitidos si es colaborador"""
    if current_user.rol in ["admin", "administrador"]:
        return "ALL"
    labs_permitidos = []
    ids_raw = getattr(current_user, 'laboratorio_ids', None)
    if isinstance(ids_raw, str) and ids_raw.strip():
        try:
            labs_permitidos = [int(x) for x in ids_raw.split(",") if x.strip()]
        except: pass
    elif isinstance(ids_raw, list):
        labs_permitidos = [int(x) for x in ids_raw]
    return labs_permitidos

def _validar_permiso_laboratorio(current_user, laboratorio_id):
    """Verifica que el colaborador no intente modificar un laboratorio ajeno"""
    permitidos = _obtener_labs_permitidos(current_user)
    if permitidos != "ALL" and laboratorio_id not in permitidos:
        raise HTTPException(status_code=403, detail="Acceso denegado: No tienes permiso sobre este laboratorio.")

def _enrich_item(item, db: Session):
    if item.laboratorio_id:
        lab = db.query(Laboratorio).filter(Laboratorio.id == item.laboratorio_id).first()
        item.laboratorio_nombre = lab.nombre if lab else None
    else:
        item.laboratorio_nombre = None
    return item

# --- RUTAS ---
@router.post("/lista", response_model=list[InventarioItemOut])
def listar_inventario(
    peticion: SistemaPeticion,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.rol not in ["admin", "colaborador", "administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado")
        
    _validar_estacion(db, peticion.uuid_sistema)
    items = crud.get_items(db)
    
    # Filtrar solo los laboratorios que le pertenecen al colaborador
    permitidos = _obtener_labs_permitidos(current_user)
    if permitidos != "ALL":
        items = [item for item in items if item.laboratorio_id in permitidos]
        
    for item in items:
        _enrich_item(item, db)
    return items

@router.post("/", response_model=InventarioItemOut)
def agregar_item(
    item: InventarioItemCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.rol not in ["admin", "colaborador", "administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado")
        
    _validar_estacion(db, item.uuid_sistema)
    _validar_permiso_laboratorio(current_user, item.laboratorio_id)
    
    lab = db.query(Laboratorio).filter(Laboratorio.id == item.laboratorio_id).first()
    if not lab:
        raise HTTPException(status_code=404, detail=f"No existe el laboratorio con ID {item.laboratorio_id}")
        
    nuevo = crud.create_item(db, item)
    _enrich_item(nuevo, db)
    return nuevo

@router.put("/{item_id}", response_model=InventarioItemOut)
def modificar_item(
    item_id: int,
    item: InventarioItemUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.rol not in ["admin", "colaborador", "administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado")
        
    _validar_estacion(db, item.uuid_sistema)
    
    if item.laboratorio_id is not None:
        _validar_permiso_laboratorio(current_user, item.laboratorio_id)
        lab = db.query(Laboratorio).filter(Laboratorio.id == item.laboratorio_id).first()
        if not lab:
            raise HTTPException(status_code=404, detail=f"No existe el laboratorio con ID {item.laboratorio_id}")
            
    updated = crud.update_item(db, item_id, item)
    if not updated:
        raise HTTPException(status_code=404, detail="Ítem no encontrado")
        
    _enrich_item(updated, db)
    return updated

@router.delete("/{item_id}")
def eliminar_item(
    item_id: int,
    peticion: SistemaPeticion,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.rol not in ["admin", "colaborador", "administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado")
        
    _validar_estacion(db, peticion.uuid_sistema)
    
    # Verificamos si tiene permiso sobre este ítem antes de borrar
    db_item = crud.get_item(db, item_id)
    if db_item and db_item.laboratorio_id:
        _validar_permiso_laboratorio(current_user, db_item.laboratorio_id)
    
    ok = crud.delete_item(db, item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Ítem no encontrado")
    return {"detail": "Ítem eliminado correctamente"}