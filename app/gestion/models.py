from sqlalchemy import Column, Integer, String
from app.db import Base

class Laboratorio(Base):
    __tablename__ = "laboratorios"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False)
    descripcion = Column(String(255), nullable=True)
    uuid_sistema = Column(String(100), unique=True, nullable=False)
    numero_serie = Column(String(100), unique=True, nullable=False)
    nombre_equipo = Column(String(100), nullable=False)
    fabricante = Column(String(100), nullable=True)
    modelo = Column(String(100), nullable=True)
    datos_inventario = Column(String, nullable=True)  # JSON completo del inventario