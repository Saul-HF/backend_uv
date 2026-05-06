from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.login import schemas, crud, auth as auth_utils
from app.db import get_db

router = APIRouter(prefix="/auth", tags=["auth"])

from fastapi import Form

@router.post("/login", response_model=schemas.Token)
def login(
    correo_institucional: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = crud.authenticate_user(db, correo_institucional, password)
    if not user:
        raise HTTPException(status_code=400, detail="Correo o contraseña incorrectos")
    access_token = auth_utils.create_access_token(data={"sub": user.correo_institucional})
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=schemas.UserOut)
def me(current_user=Depends(auth_utils.get_current_user)):
    # Normalizar laboratorio_ids a lista de enteros
    ids_raw = current_user.laboratorio_ids
    if isinstance(ids_raw, str):
        ids = [int(x) for x in ids_raw.split(",") if x]
    elif isinstance(ids_raw, list):
        ids = ids_raw
    else:
        ids = []
    current_user.laboratorio_ids = ids

    # Agregar nombres de laboratorios
    from app.gestion.models import Laboratorio
    db = next(get_db())
    if ids:
        labs = db.query(Laboratorio).filter(Laboratorio.id.in_(ids)).all()
        current_user.laboratorio_nombres = [lab.nombre for lab in labs]
    else:
        current_user.laboratorio_nombres = []
    return current_user
