from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class UuidRequest(BaseModel):
    uuid_sistema: str

class HorarioCreate(BaseModel):
    usuario_id: int
    laboratorio_id: int
    dia: str         # "Lunes", "Martes", "Miércoles", "Jueves", "Viernes"
    hora_inicio: str  # "HH:MM"
    hora_fin: str     # "HH:MM"

class HorarioUpdate(BaseModel):
    laboratorio_id: int
    dia: str         # "Lunes", "Martes", "Miércoles", "Jueves", "Viernes"
    hora_inicio: str  # "HH:MM"
    hora_fin: str     # "HH:MM"

class HorarioOut(BaseModel):
    id: int
    usuario_id: int
    laboratorio_id: int
    dia: str
    hora_inicio: str
    hora_fin: str
    creado_en: Optional[datetime] = None
    nombre_completo: Optional[str] = None

    class Config:
        from_attributes = True

# ──────────────────────────────────────────────────────────────────────────────
# Schemas para Registro de Entrada / Salida
# ──────────────────────────────────────────────────────────────────────────────

class EntradaSalidaCreate(BaseModel):
    matricula: str
    uuid_sistema: str  # <--- Agregado para leer la PC física

class RegistroHorarioOut(BaseModel):
    id: int
    horario_id: int
    usuario_id: int
    matricula: str
    tipo: str
    hora_registro: Optional[datetime] = None
    descripcion: Optional[str] = None
    status: str
    fecha: str

    class Config:
        from_attributes = True