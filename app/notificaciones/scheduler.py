"""
Scheduler de recordatorios automáticos.

Corre un job cada minuto que:
1. Calcula qué hora será en 10 minutos.
2. Busca horarios cuya hora_inicio coincida con ese valor y el día corresponda al día actual.
3. Para cada horario, verifica que no se haya enviado ya la notificación hoy.
4. Si no fue enviada, manda correo al alumno y registra el aviso.
"""

import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler

from app.db import SessionLocal
from app.horario.models import Horario
from app.models import User
from app.notificaciones.models import NotificacionEnviada
from app.notificaciones.services import send_email

logger = logging.getLogger(__name__)

# Mapa Python weekday → nombre en español (igual que en horario/crud.py)
DIAS_ES = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sábado",
    6: "Domingo",
}


def _job_recordatorios():
    """
    Función ejecutada cada minuto por APScheduler.
    Busca horarios cuya hora_inicio sea exactamente en 10 minutos y notifica al alumno.
    """
    db = SessionLocal()
    try:
        ahora        = datetime.now()
        en_10_min    = ahora + timedelta(minutes=10)
        hora_target  = en_10_min.strftime("%H:%M")   # "HH:MM"
        dia_target   = DIAS_ES.get(ahora.weekday(), "")
        fecha_hoy    = ahora.strftime("%Y-%m-%d")

        if not dia_target:
            return  # Sábado o Domingo, no hay horarios normalmente

        # Buscar horarios que coincidan
        horarios = (
            db.query(Horario)
            .filter(Horario.dia == dia_target, Horario.hora_inicio == hora_target)
            .all()
        )

        for horario in horarios:
            # Verificar si ya se notificó hoy
            ya_enviado = (
                db.query(NotificacionEnviada)
                .filter(
                    NotificacionEnviada.horario_id == horario.id,
                    NotificacionEnviada.fecha == fecha_hoy,
                    NotificacionEnviada.tipo == "recordatorio_alumno",
                )
                .first()
            )
            if ya_enviado:
                continue

            # Obtener datos del alumno
            user: User | None = db.query(User).filter(User.id == horario.usuario_id).first()
            if not user:
                continue

            asunto   = "Recordatorio SGILA — Tu horario de laboratorio comienza pronto"
            mensaje  = (
                f"Hola {user.nombre} {user.apellido_p},\n\n"
                f"Este es un recordatorio de que tu horario en el laboratorio "
                f"comenzará a las {horario.hora_inicio} (en 10 minutos).\n\n"
                f"Recuerda registrar tu entrada puntualmente.\n\n"
                f"— Sistema SGILA"
            )

            correo_ok = False

            if user.correo_institucional:
                correo_ok = send_email(user.correo_institucional, asunto, mensaje)

            if correo_ok:
                registro = NotificacionEnviada(
                    horario_id=horario.id,
                    fecha=fecha_hoy,
                    tipo="recordatorio_alumno",
                )
                db.add(registro)
                db.commit()
                logger.info(
                    "Recordatorio enviado — horario_id=%s usuario=%s correo=%s",
                    horario.id, user.correo_institucional, correo_ok
                )

    except Exception as e:
        logger.error("Error en job de recordatorios: %s", str(e))
    finally:
        db.close()


def iniciar_scheduler():
    """Inicia el scheduler en background. Llamar desde on_startup en main.py."""
    scheduler = BackgroundScheduler(timezone="America/Monterrey")
    scheduler.add_job(
        _job_recordatorios,
        trigger="cron",
        minute="*",      # cada minuto
        id="recordatorio_horarios",
        replace_existing=True,
        max_instances=1,  # evita que se amontonen si el job tarda
    )
    scheduler.start()
    logger.info("Scheduler de recordatorios iniciado")
    return scheduler
