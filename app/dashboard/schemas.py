from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class UuidRequest(BaseModel):
    uuid_sistema: str

class PeticionCreate(BaseModel):
    correo: str
    asunto: str
    mensaje: str
    laboratorio_id: int

class PeticionOut(BaseModel):
    id: int
    correo: str
    asunto: str
    mensaje: str
    laboratorio_id: int
    status: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True