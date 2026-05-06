from pydantic import BaseModel, EmailStr
from typing import Optional

class UserCreate(BaseModel):
    correo_institucional: EmailStr
    password: Optional[str] = None
    tipo: str = None  # Solo obligatorio para colaboradores y alumnos
    nombre: Optional[str] = None
    apellido_p: Optional[str] = None
    apellido_m: Optional[str] = None
    celular: Optional[str] = None
    matricula: Optional[str] = None  # 9 caracteres
    carrera: Optional[str] = None  # Hasta 1024 caracteres

class UserUpdate(BaseModel):
    correo_institucional: Optional[EmailStr] = None
    password: Optional[str] = None
    tipo: Optional[str] = None
    nombre: Optional[str] = None
    apellido_p: Optional[str] = None
    apellido_m: Optional[str] = None
    celular: Optional[str] = None
    matricula: Optional[str] = None  # 9 caracteres
    carrera: Optional[str] = None  # Hasta 1024 caracteres

class UserOut(BaseModel):
    id: int
    correo_institucional: EmailStr
    is_active: bool
    nombre: Optional[str] = None
    apellido_p: Optional[str] = None
    apellido_m: Optional[str] = None
    celular: Optional[str] = None
    matricula: Optional[str] = None  # 9 caracteres
    carrera: Optional[str] = None  # Hasta 1024 caracteres
    rol: str
    laboratorio_ids: Optional[list[int]] = None
    laboratorio_nombres: Optional[list[str]] = None
    tipo: Optional[str] = None
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class Login(BaseModel):
    username: str
    password: str
