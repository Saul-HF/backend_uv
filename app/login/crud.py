from sqlalchemy.orm import Session
from app import models
from app.login import schemas, security

def get_user_by_correo(db: Session, correo_institucional: str):
    user = db.query(models.User).filter(models.User.correo_institucional == correo_institucional).first()
    if user:
        from app.gestion.models import Laboratorio
        if user.laboratorio_ids:
            ids = [int(x) for x in user.laboratorio_ids.split(",") if x]
            labs = db.query(Laboratorio).filter(Laboratorio.id.in_(ids)).all()
            user.laboratorio_nombres = [lab.nombre for lab in labs]
        else:
            user.laboratorio_nombres = []
    return user

def create_user(db: Session, user: schemas.UserCreate):
    # Determinar rol y tipo
    if user.password:
        hashed = security.get_password_hash(user.password)
        if not user.tipo:
            # Sin tipo → admin (cualquier correo)
            rol = "admin"
            tipo = None
        else:
            # Con tipo → colaborador
            if user.tipo not in ["colaborador", "servicio"]:
                raise ValueError("El campo 'tipo' debe ser 'colaborador' o 'servicio'")
            rol = "colaborador"
            tipo = user.tipo
    else:
        # Sin contraseña → alumno
        rol = "alumno"
        if not user.tipo or user.tipo not in ["colaborador", "servicio"]:
            raise ValueError("El campo 'tipo' es obligatorio y debe ser 'colaborador' o 'servicio' para alumnos")
        tipo = user.tipo

    laboratorio_ids = None
    if rol == "admin":
        from app.gestion.models import Laboratorio
        labs = db.query(Laboratorio).all()
        if labs:
            laboratorio_ids = ",".join(str(lab.id) for lab in labs)
    # Si el usuario es alumno, asignar un hash de contraseña dummy para cumplir con NOT NULL
    if rol == "alumno":
        dummy_password = security.get_password_hash("alumno_default")
        db_user = models.User(
            correo_institucional=user.correo_institucional,
            hashed_password=dummy_password,
            nombre=user.nombre,
            apellido_p=user.apellido_p,
            apellido_m=user.apellido_m,
            celular=user.celular,
            matricula=user.matricula,
            carrera=user.carrera,
            rol=rol,
            laboratorio_ids=laboratorio_ids,
            tipo=tipo
        )
    else:
        db_user = models.User(
            correo_institucional=user.correo_institucional,
            hashed_password=hashed,
            nombre=user.nombre,
            apellido_p=user.apellido_p,
            apellido_m=user.apellido_m,
            celular=user.celular,
            matricula=user.matricula,
            carrera=user.carrera,
            rol=rol,
            laboratorio_ids=laboratorio_ids,
            tipo=tipo
        )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def authenticate_user(db: Session, correo_institucional: str, password: str):
    user = get_user_by_correo(db, correo_institucional)
    if not user:
        return None
    if not security.verify_password(password, user.hashed_password):
        return None
    return user
