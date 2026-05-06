from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ---------- Aviso a laboratorio ----------

class AvisoLaboratorioCreate(BaseModel):
    """El admin envía un aviso a un laboratorio específico (aparece en su dashboard)."""
    asunto: str
    mensaje: str
    laboratorio_id: Optional[int] = None        # identificar lab por ID
    laboratorio_nombre: Optional[str] = None    # o por nombre


class AvisoTodosLaboratoriosCreate(BaseModel):
    """El admin envía un aviso a TODOS los laboratorios (aparece en el dashboard de cada uno)."""
    asunto: str
    mensaje: str


# ---------- Aviso a usuarios ----------

class AvisoUsuariosCreate(BaseModel):
    """El admin envía correo a usuarios filtrados por rol y/o a uno en específico."""
    asunto: str
    mensaje: str
    # Destino: usar tipo_destinatario (todos de ese rol) O usuario_id (uno específico)
    tipo_destinatario: Optional[str] = None  # "admin" | "colaborador" | "alumno" | "todos"
    usuario_id: Optional[int] = None         # enviar solo a un usuario en específico
    laboratorio_id: Optional[int] = None     # filtro adicional por laboratorio
    # Datos del admin remitente — se incluyen al final del mensaje
    remitente_correo: Optional[str] = None   # correo del admin para que el destinatario pueda responder


# ---------- Respuesta ----------

class AvisoOut(BaseModel):
    id: int
    remitente_id: int
    asunto: str
    mensaje: str
    laboratorio_id: Optional[int]
    laboratorio_nombre: Optional[str]
    tipo_destinatario: Optional[str]
    usuario_id_destino: Optional[int]
    canal: Optional[str]
    tipo_aviso: str
    remitente_correo: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
