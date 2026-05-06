import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)

# ---------- Configuración SMTP (correo) ----------
SMTP_HOST     = os.getenv("SMTP_HOST", "")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM     = os.getenv("SMTP_FROM", SMTP_USER)


def send_email(destinatario: str, asunto: str, mensaje: str) -> bool:
    """
    Envía un correo electrónico usando SMTP.
    Retorna True si fue exitoso, False si hubo error.
    """
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD:
        logger.warning("Configuración SMTP incompleta. Correo no enviado a %s", destinatario)
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = asunto
        msg["From"]    = SMTP_FROM
        msg["To"]      = destinatario

        cuerpo_texto = MIMEText(mensaje, "plain", "utf-8")
        msg.attach(cuerpo_texto)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM, destinatario, msg.as_string())

        logger.info("Correo enviado a %s — Asunto: %s", destinatario, asunto)
        return True

    except Exception as e:
        logger.error("Error enviando correo a %s: %s", destinatario, str(e))
        return False
