from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.gestion import schemas, crud
from app.db import get_db

router = APIRouter(prefix="/public", tags=["public"])

@router.get("/laboratorios/", response_model=list[schemas.LaboratorioPublicOut])
def list_labs_public(db: Session = Depends(get_db)):
    """
    Endpoint público (sin autenticación).
    Devuelve la lista de laboratorios (id, nombre, descripción)
    para que cualquier persona pueda seleccionar el laboratorio
    al que desea enviar una petición.
    """
    return crud.get_laboratorios(db)