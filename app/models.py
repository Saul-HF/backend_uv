from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    correo_institucional = Column(String(320), unique=True, index=True, nullable=False)  # 320 es el máximo estándar para emails
    hashed_password = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    nombre = Column(String(100), nullable=True)
    apellido_p = Column(String(100), nullable=True)
    apellido_m = Column(String(100), nullable=True)
    celular = Column(String(20), nullable=True)
    matricula = Column(String(9), nullable=True)
    carrera = Column(String(1024), nullable=True)
    rol = Column(String(20), default="colaborador")
    # Ahora los colaboradores pueden tener hasta 2 laboratorios
    laboratorio_ids = Column(String, nullable=True)  # IDs separados por coma
    tipo = Column(String(20), nullable=True)  # colaborador, servicio, alumno
