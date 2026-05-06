from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from app.db import Base


class NotificacionEnviada(Base):
    """Control de duplicados para recordatorios automáticos de horarios."""
    __tablename__ = "notificaciones_enviadas"

    id          = Column(Integer, primary_key=True, index=True)
    horario_id  = Column(Integer, nullable=False, index=True)
    fecha       = Column(String(10), nullable=False)   # "YYYY-MM-DD"
    tipo        = Column(String(50), default="recordatorio_alumno")
    enviada_en  = Column(DateTime, default=datetime.utcnow)


class Aviso(Base):
    """Historial de avisos enviados por el admin."""
    __tablename__ = "avisos"

    id                  = Column(Integer, primary_key=True, index=True)
    remitente_id        = Column(Integer, nullable=False)          # FK users.id (sin FK formal)
    asunto              = Column(String(200), nullable=False)
    mensaje             = Column(String(2000), nullable=False)
    # Para avisos a laboratorio
    laboratorio_id      = Column(Integer, nullable=True)
    laboratorio_nombre  = Column(String(100), nullable=True)
    # Para avisos a usuarios
    tipo_destinatario   = Column(String(20), nullable=True)       # "admin" | "colaborador" | "alumno" | "todos"
    usuario_id_destino  = Column(Integer, nullable=True)          # si fue enviado a un usuario específico
    canal               = Column(String(10), nullable=True)       # "sms" | "correo" | "ambos"
    tipo_aviso          = Column(String(20), nullable=False)      # "laboratorio" | "usuarios"
    # Datos del admin remitente guardados en el historial
    remitente_correo    = Column(String(320), nullable=True)
    remitente_celular   = Column(String(20), nullable=True)
    created_at          = Column(DateTime, default=datetime.utcnow)
