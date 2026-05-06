from sqlalchemy.orm import Session
from app.dashboard import models, schemas


def create_peticion(db: Session, peticion: schemas.PeticionCreate) -> models.Peticion:
    """Guarda una nueva petición en la base de datos con status 'enable'."""
    db_peticion = models.Peticion(
        correo=peticion.correo,
        asunto=peticion.asunto,
        mensaje=peticion.mensaje,
        laboratorio_id=peticion.laboratorio_id,
        status="enable",
    )
    db.add(db_peticion)
    db.commit()
    db.refresh(db_peticion)
    return db_peticion


def get_peticiones_by_lab(db: Session, laboratorio_id: int) -> list[models.Peticion]:
    """Devuelve solo las peticiones con status 'enable' de un laboratorio específico."""
    return (
        db.query(models.Peticion)
        .filter(
            models.Peticion.laboratorio_id == laboratorio_id,
            models.Peticion.status == "enable",
        )
        .order_by(models.Peticion.created_at.desc())
        .all()
    )