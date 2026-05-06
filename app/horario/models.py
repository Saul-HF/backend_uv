from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db import Base


class Horario(Base):
    __tablename__ = "horarios"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    laboratorio_id = Column(Integer, ForeignKey("laboratorios.id"), nullable=False)
    dia = Column(String(20), nullable=False)  # "Lunes", "Martes", ...
    hora_inicio = Column(String(10), nullable=False)  # "HH:MM"
    hora_fin = Column(String(10), nullable=False)     # "HH:MM"
    creado_en = Column(DateTime(timezone=True), server_default=func.now())


class RegistroHorario(Base):
    __tablename__ = "registros_horario"

    id = Column(Integer, primary_key=True, index=True)
    horario_id = Column(Integer, ForeignKey("horarios.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    matricula = Column(String(9), nullable=False, index=True)
    tipo = Column(String(10), nullable=False)          # "entrada" | "salida"
    hora_registro = Column(DateTime(timezone=True), server_default=func.now())
    descripcion = Column(String(500), nullable=True)
    status = Column(String(10), nullable=False, default="disable")  # "enable" | "disable"
    fecha = Column(String(10), nullable=False)         # "YYYY-MM-DD"