import logging
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import urlencode

from app.core.config import settings


logger = logging.getLogger(__name__)


def send_email(recipient: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    if settings.SMTP_SECURITY == "ssl":
        server = smtplib.SMTP_SSL(
            settings.SMTP_HOST, settings.SMTP_PORT,
            timeout=settings.SMTP_TIMEOUT_SECONDS, context=ssl.create_default_context(),
        )
    else:
        server = smtplib.SMTP(
            settings.SMTP_HOST, settings.SMTP_PORT,
            timeout=settings.SMTP_TIMEOUT_SECONDS,
        )
    with server:
        if settings.SMTP_SECURITY == "starttls":
            server.starttls(context=ssl.create_default_context())
        if settings.SMTP_USERNAME:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(message)


def send_password_reset(recipient: str, token: str) -> None:
    link = f"{settings.FRONTEND_BASE_URL.rstrip('/')}/redefinir-senha?{urlencode({'token': token})}"
    try:
        send_email(
            recipient,
            "Redefinição de senha do Culture OS",
            "Recebemos um pedido para redefinir sua senha.\n\n"
            f"Acesse este link em até 30 minutos: {link}\n\n"
            "Se você não fez esse pedido, ignore esta mensagem. Sua senha não foi alterada.",
        )
    except (OSError, smtplib.SMTPException):
        logger.error("Falha no envio de uma mensagem de redefinição de senha")


def send_password_changed(recipient: str) -> None:
    try:
        send_email(
            recipient,
            "Senha alterada no Culture OS",
            "Sua senha do Culture OS foi alterada.\n\n"
            "Se você não fez essa alteração, entre em contato com o responsável pelo sistema.",
        )
    except (OSError, smtplib.SMTPException):
        logger.error("Falha no envio de uma confirmação de alteração de senha")
