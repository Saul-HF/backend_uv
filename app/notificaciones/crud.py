from sqlalchemy.orm import Session
from app.notificaciones import models, schemas
from app.notificaciones.services import send_email
from app.models import User
from app.gestion.models import Laboratorio


# ─────────────────────────────────────────────
# Helpers internos
# ─────────────────────────────────────────────

def _usuario_en_laboratorio(user: User, laboratorio_id: int) -> bool:
    """Comprueba si un usuario tiene el laboratorio_id en su campo laboratorio_ids."""
    if not user.laboratorio_ids:
        return False
    ids = [int(x) for x in user.laboratorio_ids.split(",") if x.strip()]
    return laboratorio_id in ids


def _resolver_laboratorio(db: Session, laboratorio_id: int | None, laboratorio_nombre: str | None):
    """Devuelve el objeto Laboratorio resolviendo por ID o nombre."""
    if laboratorio_id:
        return db.query(Laboratorio).filter(Laboratorio.id == laboratorio_id).first()
    if laboratorio_nombre:
        return db.query(Laboratorio).filter(Laboratorio.nombre == laboratorio_nombre).first()
    return None


# ─────────────────────────────────────────────
# Aviso a laboratorio (aparece en dashboard)
# ─────────────────────────────────────────────

def _construir_firma_remitente(remitente: User, correo: str | None) -> str:
    """
    Genera el bloque de firma del admin que se adjunta al final del mensaje.
    """
    lineas = [f"\n\n— Enviado por: {remitente.nombre} {remitente.apellido_p}"]
    lineas.append(f"   Correo: {correo or remitente.correo_institucional}")
    lineas.append("   Sistema SGILA")
    return "\n".join(lineas)


def crear_aviso_laboratorio(
    db: Session,
    datos: schemas.AvisoLaboratorioCreate,
    remitente_id: int
) -> models.Aviso:
    """
    Registra un aviso dirigido a un laboratorio.
    Crea una Peticion para que aparezca en el dashboard del laboratorio
    y guarda el aviso en el historial del admin.
    """
    lab = _resolver_laboratorio(db, datos.laboratorio_id, datos.laboratorio_nombre)
    if not lab:
        raise ValueError("Laboratorio no encontrado")

    # Crear entrada en Peticion para que aparezca en el dashboard del lab
    from app.dashboard.models import Peticion
    peticion = Peticion(
        correo="admin@sgila.sistema",
        asunto=datos.asunto,
        mensaje=datos.mensaje,
        laboratorio_id=lab.id,
        status="enable"
    )
    db.add(peticion)

    # Registrar en historial de avisos
    aviso = models.Aviso(
        remitente_id=remitente_id,
        asunto=datos.asunto,
        mensaje=datos.mensaje,
        laboratorio_id=lab.id,
        laboratorio_nombre=lab.nombre,
        tipo_aviso="laboratorio",
    )
    db.add(aviso)
    db.commit()
    db.refresh(aviso)
    return aviso


def crear_aviso_todos_laboratorios(
    db: Session,
    datos: schemas.AvisoTodosLaboratoriosCreate,
    remitente_id: int
) -> dict:
    """
    Envía el aviso a TODOS los laboratorios registrados.
    Crea una Peticion en el dashboard de cada laboratorio y
    guarda un registro en el historial por cada uno.
    """
    from app.dashboard.models import Peticion

    labs = db.query(Laboratorio).all()
    if not labs:
        raise ValueError("No hay laboratorios registrados en el sistema")

    avisos_creados = 0
    for lab in labs:
        peticion = Peticion(
            correo="admin@sgila.sistema",
            asunto=datos.asunto,
            mensaje=datos.mensaje,
            laboratorio_id=lab.id,
            status="enable"
        )
        db.add(peticion)

        aviso = models.Aviso(
            remitente_id=remitente_id,
            asunto=datos.asunto,
            mensaje=datos.mensaje,
            laboratorio_id=lab.id,
            laboratorio_nombre=lab.nombre,
            tipo_aviso="laboratorio",
        )
        db.add(aviso)
        avisos_creados += 1

    db.commit()
    return {
        "laboratorios_notificados": avisos_creados,
        "nombres": [lab.nombre for lab in labs],
    }


# ─────────────────────────────────────────────
# Aviso a usuarios (correo)
# ─────────────────────────────────────────────

def crear_aviso_usuarios(
    db: Session,
    datos: schemas.AvisoUsuariosCreate,
    remitente_id: int
) -> dict:
    """
    Envía correo a:
    - Un usuario en específico (si se proporciona usuario_id), O
    - Todos los usuarios de un rol (tipo_destinatario), con filtro opcional por laboratorio.
    Incluye firma del admin remitente al final del mensaje.
    """
    remitente: User | None = db.query(User).filter(User.id == remitente_id).first()
    firma = _construir_firma_remitente(remitente, datos.remitente_correo) if remitente else ""
    mensaje_completo = datos.mensaje + firma

    # ── Resolver destinatarios ──────────────────────────────────────────
    if datos.usuario_id:
        # Modo: usuario específico (cualquier rol)
        user_especifico = db.query(User).filter(
            User.id == datos.usuario_id, User.is_active.isnot(False)
        ).first()
        if not user_especifico:
            raise ValueError(f"Usuario con id={datos.usuario_id} no encontrado o inactivo")
        usuarios = [user_especifico]
    else:
        # Modo: todos los del tipo/rol (o todos si no se especifica)
        query = db.query(User).filter(User.is_active.isnot(False))
        if datos.tipo_destinatario and datos.tipo_destinatario != "todos":
            if datos.tipo_destinatario == "alumno":
                # "alumno" abarca: rol=alumno + rol=colaborador (alumnos que ayudan en el lab)
                query = query.filter(
                    User.rol.in_(["alumno", "colaborador"]) | (User.tipo == "alumno")
                )
            else:
                # admin o colaborador: filtrar exactamente por rol o tipo
                query = query.filter(
                    (User.rol == datos.tipo_destinatario) | (User.tipo == datos.tipo_destinatario)
                )
        usuarios: list[User] = query.all()
        # Filtro adicional por laboratorio
        if datos.laboratorio_id:
            usuarios = [u for u in usuarios if _usuario_en_laboratorio(u, datos.laboratorio_id)]

    # ── Enviar notificaciones ───────────────────────────────────────────
    envios_correo = 0
    errores       = 0

    for user in usuarios:
        ok = send_email(user.correo_institucional, datos.asunto, mensaje_completo)
        if ok:
            envios_correo += 1
        else:
            errores += 1

    # ── Registrar en historial ──────────────────────────────────────────
    aviso = models.Aviso(
        remitente_id=remitente_id,
        asunto=datos.asunto,
        mensaje=datos.mensaje,
        laboratorio_id=datos.laboratorio_id,
        tipo_destinatario=datos.tipo_destinatario,
        usuario_id_destino=datos.usuario_id,
        tipo_aviso="usuarios",
        remitente_correo=datos.remitente_correo,
    )
    db.add(aviso)
    db.commit()
    db.refresh(aviso)

    return {
        "aviso_id": aviso.id,
        "destinatarios_encontrados": len(usuarios),
        "correos_enviados": envios_correo,
        "errores": errores
    }


# ─────────────────────────────────────────────
# Historial de avisos
# ─────────────────────────────────────────────

def obtener_avisos(db: Session, remitente_id: int | None = None) -> list[models.Aviso]:
    query = db.query(models.Aviso)
    if remitente_id:
        query = query.filter(models.Aviso.remitente_id == remitente_id)
    return query.order_by(models.Aviso.created_at.desc()).all()
