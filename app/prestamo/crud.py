from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.prestamo import models, schemas

# ─── Registrar un préstamo ────────────────────────────────────────────────────
def create_prestamo(db: Session, prestamo: schemas.PrestamoCreate, laboratorio_id: int) -> models.Prestamo:
    """Crea un nuevo préstamo con status 'enable' y lo asocia al laboratorio dado."""
    db_prestamo = models.Prestamo(
        nombre_completo=prestamo.nombre_completo,
        matricula=prestamo.matricula,
        descripcion=prestamo.descripcion,
        laboratorio_id=laboratorio_id,
        status="enable",
    )
    db.add(db_prestamo)
    db.commit()
    db.refresh(db_prestamo)
    return db_prestamo

# ─── Obtener préstamos de un laboratorio ─────────────────────────────────────
def get_prestamos_by_lab(db: Session, laboratorio_id: int) -> list[models.Prestamo]:
    """Devuelve todos los préstamos (enable y disable) de un laboratorio específico."""
    return (
        db.query(models.Prestamo)
        .filter(models.Prestamo.laboratorio_id == laboratorio_id)
        .order_by(models.Prestamo.fecha_hora_registro.desc())
        .all()
    )

# ─── Registrar devolución (cambia status a 'disable') ────────────────────────
def registrar_devolucion(db: Session, matricula: str, laboratorio_id: int) -> models.Prestamo | None:
    """
    Busca el préstamo activo (enable) más reciente de la matrícula en el laboratorio dado.
    Cambia su status a 'disable' y registra la fecha/hora de término.
    Retorna el préstamo actualizado, o None si no existe ninguno activo.
    """
    prestamo = (
        db.query(models.Prestamo)
        .filter(
            models.Prestamo.matricula == matricula,
            models.Prestamo.laboratorio_id == laboratorio_id,
            models.Prestamo.status == "enable",
        )
        .order_by(models.Prestamo.fecha_hora_registro.desc())
        .first()
    )
    if not prestamo:
        return None
    prestamo.status = "disable"
    prestamo.fecha_hora_termino = datetime.now(timezone.utc)
    db.commit()
    db.refresh(prestamo)
    return prestamo