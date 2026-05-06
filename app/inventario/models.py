from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from app.db import Base


class InventarioItem(Base):
    """
    Inventario manual de equipos por laboratorio.
    Cada registro representa una máquina dentro de un laboratorio.
    """
    __tablename__ = "inventario_items"

    id = Column(Integer, primary_key=True, index=True)

    # Identificación
    maquina_numero = Column(Integer, nullable=False)          # Número de máquina dentro del lab
    laboratorio_id = Column(Integer, ForeignKey("laboratorios.id"), nullable=True)  # NULL si el lab fue eliminado

    # Números de inventario
    inventario_cpu = Column(String(100), nullable=True)       # #inventario CPU
    inventario_monitor = Column(String(100), nullable=True)   # #inventario Monitor

    # Periféricos (si/no)
    adaptador_hdmi = Column(Boolean, nullable=True)
    mouse = Column(Boolean, nullable=True)
    teclado = Column(Boolean, nullable=True)
    lector = Column(Boolean, nullable=True)
    monitor_pantalla = Column(Boolean, nullable=True)         # monitor (si/no)
    cable_red = Column(Boolean, nullable=True)
    internet = Column(Boolean, nullable=True)

    # Hardware
    ram = Column(String(100), nullable=True)
    disco_duro = Column(String(200), nullable=True)
    estado_disco_duro = Column(String(100), nullable=True)    # Ej: Bueno, Regular, Malo

    # Red
    mac_windows = Column(String(50), nullable=True)
    mac_linux = Column(String(50), nullable=True)
    direccion_ip = Column(String(50), nullable=True)

    # Sistema operativo
    sistema_operativo = Column(String(200), nullable=True)
