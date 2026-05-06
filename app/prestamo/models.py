from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.db import Base


class Prestamo(Base):
    __tablename__ = "prestamos"

    id = Column(Integer, primary_key=True, index=True)
    nombre_completo = Column(String(300), nullable=False)
    matricula = Column(String(9), nullable=False, index=True)
    descripcion = Column(String(1000), nullable=False)
    laboratorio_id = Column(Integer, nullable=False, index=True)
    status = Column(String(10), nullable=False, default="enable")  # "enable" o "disable"
    fecha_hora_registro = Column(DateTime(timezone=True), server_default=func.now())
    fecha_hora_termino = Column(DateTime(timezone=True), nullable=True)
