from pydantic import BaseModel
from datetime import datetime
from typing import Optional

# --- Entrada genérica para pedir listas ---
class UuidRequest(BaseModel):
    uuid_sistema: str

# ─── Entrada para registrar un préstamo ───────────────────────────────────────
class PrestamoCreate(BaseModel):
    nombre_completo: str
    matricula: str
    descripcion: str
    uuid_sistema: str

# ─── Entrada para registrar una devolución ────────────────────────────────────
class DevolucionIn(BaseModel):
    matricula: str
    uuid_sistema: str

# ─── Salida de un préstamo ─────────────────────────────────────────────────────
class PrestamoOut(BaseModel):
    id: int
    nombre_completo: str
    matricula: str
    descripcion: str
    laboratorio_id: int
    status: str
    fecha_hora_registro: datetime
    fecha_hora_termino: Optional[datetime] = None

    class Config:
        from_attributes = True