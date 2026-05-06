from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
from app.login.schemas import UserCreate, UserUpdate

# --- Para peticiones que solo validan hardware (Lista, Eliminar, Asignar) ---
class SistemaPeticion(BaseModel):
    uuid_sistema: str

# ==========================================
# ESQUEMAS DE USUARIOS (Los que hacían falta)
# ==========================================
class UserCreateRequest(UserCreate):
    uuid_sistema: str

class UserUpdateRequest(UserUpdate):
    uuid_sistema: str


# ==========================================
# ESQUEMAS DE LABORATORIOS
# ==========================================
class LaboratorioUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    uuid_sistema: str  # Obligatorio para validar la PC

class LaboratorioCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    uuid_sistema: str
    numero_serie: str
    nombre_equipo: str
    fabricante: Optional[str] = None
    modelo: Optional[str] = None
    datos_inventario: Optional[Dict[str, Any]] = None 

class LaboratorioOut(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str] = None
    uuid_sistema: str
    numero_serie: str
    nombre_equipo: str
    fabricante: Optional[str] = None
    modelo: Optional[str] = None
    datos_inventario: Optional[str] = None

    class Config:
        from_attributes = True

class LaboratorioPublicOut(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str] = None

    class Config:
        from_attributes = True