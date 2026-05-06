import subprocess


def get_uuid_sistema() -> str | None:
    """Obtiene el UUID de la computadora donde corre el backend (igual que al crear un lab)."""
    try:
        uuid = subprocess.check_output(
            ['powershell', '-Command',
             'Get-CimInstance -ClassName Win32_ComputerSystemProduct | Select-Object -ExpandProperty UUID'],
            stderr=subprocess.DEVNULL, text=True, timeout=10
        ).strip()
        return uuid if uuid else None
    except Exception:
        return None
