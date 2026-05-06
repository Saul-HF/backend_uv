from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.db import get_db
from app.login.auth import get_current_user
from app import models
from app.login.schemas import UserOut
from app.login.security import get_password_hash
from app.gestion.models import Laboratorio
from pydantic import BaseModel

router = APIRouter(prefix="/gestion/usuarios", tags=["gestion"])

# --- ESQUEMAS LOCALES ---
class SistemaPeticion(BaseModel):
    uuid_sistema: str

# --- FUNCIONES AUXILIARES ---
def _validar_estacion(db: Session, uuid_sistema: str):
    estacion = db.query(Laboratorio).filter(Laboratorio.uuid_sistema == uuid_sistema).first()
    if not estacion:
        raise HTTPException(status_code=403, detail="Operación rechazada: Estación no autorizada por GELSOFT.")
    return estacion

def _normalizar_usuario(usuario, db):
    # Convierte de forma segura el texto "1,2,3" a una lista real [1, 2, 3] para que FastAPI no colapse
    ids_raw = usuario.laboratorio_ids
    ids = []
    if isinstance(ids_raw, str) and ids_raw.strip():
        try:
            ids = [int(x) for x in ids_raw.split(",") if x.strip()]
        except:
            pass
    elif isinstance(ids_raw, list):
        ids = ids_raw
        
    usuario.laboratorio_ids = ids
    if ids:
        labs = db.query(Laboratorio).filter(Laboratorio.id.in_(ids)).all()
        usuario.laboratorio_nombres = [lab.nombre for lab in labs]
    else:
        usuario.laboratorio_nombres = []
    return usuario


# --- RUTAS ---
@router.post("/lista", response_model=list[UserOut])
def listar_usuarios_seguro(peticion: SistemaPeticion, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.rol not in ["admin", "colaborador"]:
        raise HTTPException(status_code=403, detail="No autorizado.")
    
    _validar_estacion(db, peticion.uuid_sistema)
    usuarios = db.query(models.User).all()
    for u in usuarios:
        _normalizar_usuario(u, db)
    return usuarios

@router.get("/", response_model=list[UserOut])
def listar_usuarios(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.rol not in ["admin", "colaborador"]:
        raise HTTPException(status_code=403, detail="Solo admin o colaborador puede ver usuarios")
    usuarios = db.query(models.User).all()
    for u in usuarios:
        _normalizar_usuario(u, db)
    return usuarios

@router.post("/", response_model=UserOut)
def crear_usuario(payload: dict = Body(...), db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.rol != "admin":
        raise HTTPException(status_code=403, detail="Solo el administrador puede crear usuarios.")
        
    # Validación de estación de hardware segura
    uuid_sistema = payload.get("uuid_sistema", "4ADA40B0-2238-FE4C-8948-C0C9B6811D74")
    _validar_estacion(db, uuid_sistema)
    
    correo = payload.get("correo_institucional")
    if not correo:
        raise HTTPException(status_code=400, detail="El correo es obligatorio.")

    existe = db.query(models.User).filter(models.User.correo_institucional == correo).first()
    if existe:
        raise HTTPException(status_code=400, detail="Este correo institucional ya se encuentra registrado.")
        
    password = payload.get("password", "12345")
    rol = payload.get("rol", "alumno")

    nuevo_usuario = models.User(
        correo_institucional=correo,
        hashed_password=get_password_hash(password),
        rol=rol,
        nombre=payload.get("nombre"),
        apellido_p=payload.get("apellido_p"),
        apellido_m=payload.get("apellido_m"),
        matricula=payload.get("matricula"),
        celular=payload.get("celular"),
        carrera=payload.get("carrera"),
        tipo=payload.get("tipo")
    )
    
    # Si estamos creando un Administrador, se le asignan todos los laboratorios automáticamente
    if rol in ["admin", "administrador"]:
        todos_labs = db.query(Laboratorio).all()
        ids = [lab.id for lab in todos_labs]
        nuevo_usuario.laboratorio_ids = ",".join(str(x) for x in ids)
        
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return _normalizar_usuario(nuevo_usuario, db)

@router.put("/{user_id}", response_model=UserOut)
def editar_usuario(user_id: int, payload: dict = Body(...), db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.rol != "admin":
        raise HTTPException(status_code=403, detail="Solo el administrador puede editar usuarios.")
        
    uuid_sistema = payload.get("uuid_sistema", "4ADA40B0-2238-FE4C-8948-C0C9B6811D74")
    _validar_estacion(db, uuid_sistema)

    usuario = db.query(models.User).filter(models.User.id == user_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    # Actualizar campos dinámicamente sin fallos de esquema
    campos_permitidos = ["correo_institucional", "rol", "tipo", "nombre", "apellido_p", "apellido_m", "matricula", "celular", "carrera"]
    for campo in campos_permitidos:
        if campo in payload:
            setattr(usuario, campo, payload[campo])
            
    if payload.get("password"):
        usuario.hashed_password = get_password_hash(payload["password"])
         
    # En caso de que alguien haya sido ascendido a admin, se le dan todos los permisos
    if usuario.rol in ["admin", "administrador"]:
        todos_labs = db.query(Laboratorio).all()
        ids = [lab.id for lab in todos_labs]
        usuario.laboratorio_ids = ",".join(str(x) for x in ids)
        
    db.commit()
    db.refresh(usuario)
    return _normalizar_usuario(usuario, db)

@router.post("/eliminar/{user_id}")
def eliminar_usuario_seguro(user_id: int, peticion: SistemaPeticion, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.rol != "admin":
        raise HTTPException(status_code=403, detail="Solo el administrador puede eliminar usuarios.")
    
    _validar_estacion(db, peticion.uuid_sistema)
    
    usuario = db.query(models.User).filter(models.User.id == user_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
        
    db.delete(usuario)
    db.commit()
    return {"mensaje": "Usuario retirado del sistema correctamente."}

@router.delete("/{user_id}")
def eliminar_usuario(user_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    usuario = db.query(models.User).filter(models.User.id == user_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if current_user.rol == "admin":
        pass  # Admin puede eliminar a cualquiera
    elif current_user.rol == "colaborador":
        if usuario.rol != "alumno":
            raise HTTPException(status_code=403, detail="Colaborador solo puede eliminar alumnos")
    else:
        raise HTTPException(status_code=403, detail="No autorizado")
    db.delete(usuario)
    db.commit()
    return {"mensaje": "Usuario eliminado"}