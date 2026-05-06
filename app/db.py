import os
from dotenv import load_dotenv
load_dotenv()
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from typing import Generator

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401
    from app.gestion import models as gestion_models  # noqa: F401
    from app.inventario import models as inventario_models  # noqa: F401
    from app.dashboard import models as dashboard_models  # noqa: F401
    from app.prestamo import models as prestamo_models  # noqa: F401
    from app.horario import models as horario_models  # noqa: F401
    from app.notificaciones import models as notificaciones_models  # noqa: F401
    Base.metadata.create_all(bind=engine)

    # Crear admin default si no existe
    from sqlalchemy.orm import Session
    session = Session(bind=engine)
    admin_email = os.getenv("DEFAULT_ADMIN_EMAIL")
    admin_password = os.getenv("DEFAULT_ADMIN_PASSWORD")
    if not admin_email or not admin_password:
        raise RuntimeError("Las variables de entorno DEFAULT_ADMIN_EMAIL y DEFAULT_ADMIN_PASSWORD son obligatorias para crear el usuario admin por defecto.")
    admin = session.query(models.User).filter(models.User.correo_institucional == admin_email).first()
    if not admin:
        from app.login.security import get_password_hash
        hashed = get_password_hash(admin_password)
        admin = models.User(
            correo_institucional=admin_email,
            hashed_password=hashed,
            nombre="Admin",
            apellido_p="Default",
            rol="admin",
            is_active=True,
            tipo=None,
            laboratorio_ids=None
        )
        session.add(admin)
        session.commit()
    session.close()
