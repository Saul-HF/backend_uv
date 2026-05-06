import subprocess
import platform
import json


def recolectar_todo_inventario(nombre_laboratorio=None):
    """Recolecta toda la información del sistema como el script original."""
    def powershell(cmd):
        try:
            return subprocess.check_output([
                'powershell', '-Command', cmd
            ], stderr=subprocess.DEVNULL, text=True, timeout=10).strip()
        except Exception:
            return None

    # Identificadores
    uuid = powershell('Get-CimInstance -ClassName Win32_ComputerSystemProduct | Select-Object -ExpandProperty UUID')
    numero_serie = powershell('Get-CimInstance -ClassName Win32_BIOS | Select-Object -ExpandProperty SerialNumber')
    nombre_equipo = platform.node()

    # Hardware
    try:
        info = powershell('Get-ComputerInfo | Select-Object CsManufacturer, CsModel | ConvertTo-Json')
        info = json.loads(info) if info else {}
        fabricante = info.get('CsManufacturer', 'Desconocido')
        modelo = info.get('CsModel', 'Desconocido')
    except Exception:
        fabricante = 'Desconocido'
        modelo = 'Desconocido'
    cpu = powershell('Get-CimInstance -ClassName Win32_Processor | Select-Object -ExpandProperty Name') or platform.processor()
    ram_gb = powershell('(Get-CimInstance Win32_PhysicalMemory | Measure-Object -Property capacity -Sum).sum / 1gb')
    try:
        ram_gb = f"{round(float(ram_gb), 2)} GB" if ram_gb else "NO DISPONIBLE"
    except Exception:
        ram_gb = "NO DISPONIBLE"
    discos = powershell('Get-CimInstance -ClassName Win32_LogicalDisk -Filter "DriveType=3" | Select-Object DeviceID, Size, FreeSpace | ConvertTo-Json')
    try:
        discos = json.loads(discos) if discos else []
        if isinstance(discos, dict):
            discos = [discos]
        info_discos = []
        for disco in discos:
            device = disco.get('DeviceID', 'N/A')
            size_gb = round(disco.get('Size', 0) / (1024**3), 2) if disco.get('Size') else 0
            free_gb = round(disco.get('FreeSpace', 0) / (1024**3), 2) if disco.get('FreeSpace') else 0
            info_discos.append({
                'unidad': device,
                'tamaño_total_gb': size_gb,
                'espacio_libre_gb': free_gb
            })
    except Exception:
        info_discos = []

    # Red
    adaptadores = powershell('Get-NetAdapter | Where-Object {$_.Status -eq "Up"} | Select-Object Name, MacAddress | ConvertTo-Json')
    try:
        adaptadores = json.loads(adaptadores) if adaptadores else []
        if isinstance(adaptadores, dict):
            adaptadores = [adaptadores]
        macs = []
        for adaptador in adaptadores:
            nombre = adaptador.get('Name', 'Desconocido')
            mac = adaptador.get('MacAddress', 'N/A')
            macs.append({'adaptador': nombre, 'mac': mac})
    except Exception:
        macs = []

    # Dirección IP
    ip_raw = powershell(
        'Get-NetIPAddress | Where-Object {$_.AddressFamily -eq "IPv4" -and $_.PrefixOrigin -ne "WellKnown"} '
        '| Select-Object -First 1 -ExpandProperty IPAddress'
    )
    direccion_ip = ip_raw.strip() if ip_raw else 'NO DISPONIBLE'

    # MAC Windows (primer adaptador activo)
    mac_windows = macs[0]['mac'] if macs else 'NO DISPONIBLE'

    # SO
    so_info = powershell('Get-ComputerInfo | Select-Object OsName, OsVersion, OsBuildNumber | ConvertTo-Json')
    try:
        so_info = json.loads(so_info) if so_info else {}
        os_name = so_info.get('OsName', 'Windows')
        os_version = so_info.get('OsVersion', platform.version())
        os_build = so_info.get('OsBuildNumber', 'N/A')
    except Exception:
        os_name = platform.system()
        os_version = platform.version()
        os_build = 'N/A'

    # Ubicación
    from datetime import datetime
    ubicacion = {
        'laboratorio': nombre_laboratorio if nombre_laboratorio else 'NO ESPECIFICADO',
        'fecha_registro': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

    return {
        'identificadores': {
            'uuid_sistema': uuid or 'NO DISPONIBLE',
            'numero_serie': numero_serie or 'NO DISPONIBLE',
            'nombre_equipo': nombre_equipo
        },
        'hardware': {
            'fabricante': fabricante,
            'modelo': modelo,
            'procesador': cpu,
            'memoria_ram': ram_gb,
            'discos': info_discos
        },
        'red': {
            'adaptadores': macs
        },
        'sistema_operativo': {
            'nombre': os_name,
            'version': os_version,
            'build': os_build
        },
        'ubicacion': ubicacion,
        # Campos clave para inventario
        'direccion_ip': direccion_ip,
        'mac_windows': mac_windows,
    }
