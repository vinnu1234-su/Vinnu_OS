from __future__ import annotations

import os
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage

from dotenv import load_dotenv


class EmailConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int
    username: str
    password: str
    from_email: str
    use_tls: bool
    use_ssl: bool
    timeout: float


def get_smtp_settings() -> SmtpSettings:
    load_dotenv()
    host = os.getenv("SMTP_HOST", "").strip()
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    from_email = os.getenv("SMTP_FROM_EMAIL", "").strip()
    if not all((host, username, password, from_email)):
        raise EmailConfigurationError(
            "SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD, and SMTP_FROM_EMAIL are required"
        )
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
        timeout = float(os.getenv("SMTP_TIMEOUT_SECONDS", "15"))
    except ValueError as exc:
        raise EmailConfigurationError("SMTP port and timeout must be numeric") from exc
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes", "on"}
    use_ssl = os.getenv("SMTP_USE_SSL", "false").strip().lower() in {"1", "true", "yes", "on"}
    if use_tls and use_ssl:
        raise EmailConfigurationError("Enable either SMTP TLS or SMTP SSL, not both")
    if not 1 <= port <= 65535 or timeout <= 0:
        raise EmailConfigurationError("SMTP port or timeout is outside the valid range")
    return SmtpSettings(
        host=host,
        port=port,
        username=username,
        password=password,
        from_email=from_email,
        use_tls=use_tls,
        use_ssl=use_ssl,
        timeout=timeout,
    )


def send_password_reset_otp(*, to_email: str, full_name: str, otp: str) -> None:
    settings = get_smtp_settings()
    message = EmailMessage()
    message["Subject"] = "Your VinnuOS password reset code"
    message["From"] = settings.from_email
    message["To"] = to_email
    message.set_content(
        f"Hello {full_name},\n\n"
        f"Your VinnuOS password reset code is: {otp}\n\n"
        "This code expires in 10 minutes and can be used once. "
        "If you did not request a password reset, you can ignore this email.\n\n"
        "VinnuOS Platform Administration"
    )

    context = ssl.create_default_context()
    if settings.use_ssl:
        client = smtplib.SMTP_SSL(
            settings.host,
            settings.port,
            timeout=settings.timeout,
            context=context,
        )
    else:
        client = smtplib.SMTP(settings.host, settings.port, timeout=settings.timeout)
    with client as smtp:
        smtp.ehlo()
        if settings.use_tls:
            smtp.starttls(context=context)
            smtp.ehlo()
        smtp.login(settings.username, settings.password)
        smtp.send_message(message)
