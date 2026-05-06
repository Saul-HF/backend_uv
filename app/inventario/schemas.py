from pydantic import BaseModel
from typing import Optional

# --- ESQUEMA DE SEGURIDAD ---
class SistemaPeticion(BaseModel):
    uuid_sistema: str

class InventarioItemCreate(BaseModel):
    uuid_sistema: str                         # Requerido por seguridad GELSOFT
    maquina_numero: int
    laboratorio_id: int                       # Debe coincidir con un laboratorio existente

    inventario_cpu: Optional[str] = None
    inventario_monitor: Optional[str] = None

    adaptador_hdmi: Optional[bool] = None
    mouse: Optional[bool] = None
    teclado: Optional[bool] = None
    lector: Optional[bool] = None
    monitor_pantalla: Optional[bool] = None
    cable_red: Optional[bool] = None
    internet: Optional[bool] = None

    ram: Optional[str] = None
    disco_duro: Optional[str] = None
    estado_disco_duro: Optional[str] = None

    mac_windows: Optional[str] = None
    mac_linux: Optional[str] = None
    direccion_ip: Optional[str] = None

    sistema_operativo: Optional[str] = None


class InventarioItemUpdate(BaseModel):
    uuid_sistema: str                         # Requerido por seguridad GELSOFT
    maquina_numero: Optional[int] = None
    laboratorio_id: Optional[int] = None

    inventario_cpu: Optional[str] = None
    inventario_monitor: Optional[str] = None

    adaptador_hdmi: Optional[bool] = None
    mouse: Optional[bool] = None
    teclado: Optional[bool] = None
    lector: Optional[bool] = None
    monitor_pantalla: Optional[bool] = None
    cable_red: Optional[bool] = None
    internet: Optional[bool] = None

    ram: Optional[str] = None
    disco_duro: Optional[str] = None
    estado_disco_duro: Optional[str] = None

    mac_windows: Optional[str] = None
    mac_linux: Optional[str] = None
    direccion_ip: Optional[str] = None

    sistema_operativo: Optional[str] = None


class InventarioItemOut(BaseModel):
    id: int
    maquina_numero: int
    laboratorio_id: Optional[int] = None      # Puede ser NULL si el laboratorio fue eliminado
    laboratorio_nombre: Optional[str] = None  # Se rellena desde el router

    inventario_cpu: Optional[str] = None
    inventario_monitor: Optional[str] = None

    adaptador_hdmi: Optional[bool] = None
    mouse: Optional[bool] = None
    teclado: Optional[bool] = None
    lector: Optional[bool] = None
    monitor_pantalla: Optional[bool] = None
    cable_red: Optional[bool] = None
    internet: Optional[bool] = None

    ram: Optional[str] = None
    disco_duro: Optional[str] = None
    estado_disco_duro: Optional[str] = None

    mac_windows: Optional[str] = None
    mac_linux: Optional[str] = None
    direccion_ip: Optional[str] = None

    sistema_operativo: Optional[str] = None

    class Config:
        from_attributes = True