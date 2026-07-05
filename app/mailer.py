import smtplib
from email.message import EmailMessage

from flask import current_app


def send_verification_email(to_email: str, verification_url: str) -> tuple[bool, str]:
    host = current_app.config.get("SMTP_HOST", "")
    port = int(current_app.config.get("SMTP_PORT", "587"))
    username = current_app.config.get("SMTP_USERNAME", "")
    password = current_app.config.get("SMTP_PASSWORD", "")
    use_tls = str(current_app.config.get("SMTP_USE_TLS", "yes")).strip().lower() in {"yes", "true", "1"}
    from_email = current_app.config.get("SMTP_FROM_EMAIL", username or "no-reply@example.com")

    if not host or not username or not password:
        return False, "Configuration SMTP incomplete (host/username/password)."

    msg = EmailMessage()
    msg["Subject"] = "Verification de votre compte"
    msg["From"] = from_email
    msg["To"] = to_email
    msg.set_content(
        "Bienvenue.\n\n"
        "Cliquez sur ce lien pour verifier votre compte:\n"
        f"{verification_url}\n\n"
        "Si vous n'etes pas a l'origine de cette demande, ignorez ce message."
    )
    msg.add_alternative(
        f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #0f172a;">
            <h2>Verification de votre compte</h2>
            <p>Bienvenue sur Flask Forecast.</p>
            <p>Pour activer votre compte, cliquez sur le bouton ci-dessous:</p>
            <p>
              <a href="{verification_url}" style="display:inline-block;padding:10px 14px;background:#2563eb;color:#ffffff;text-decoration:none;border-radius:8px;">
                Verifier mon email
              </a>
            </p>
            <p style="font-size:12px;color:#64748b;">Si vous n'etes pas a l'origine de cette demande, ignorez ce message.</p>
          </body>
        </html>
        """,
        subtype="html",
    )

    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            if use_tls:
                server.starttls()
            if username:
                server.login(username, password)
            server.send_message(msg)
        return True, "Email envoye."
    except Exception as exc:
        return False, str(exc)
