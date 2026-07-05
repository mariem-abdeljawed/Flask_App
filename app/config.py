import os


def get_config() -> dict[str, str]:
    return {
        "SECRET_KEY": os.getenv("SECRET_KEY", "dev-secret-key"),
        "FLASK_ENV": os.getenv("FLASK_ENV", "development"),
        "DB_DRIVER": os.getenv("DB_DRIVER", "SQL Server"),
        "DB_HOST": os.getenv("DB_HOST", "localhost"),
        "DB_PORT": os.getenv("DB_PORT", ""),
        "DB_NAME": os.getenv("DB_NAME", ""),
        "DB_USER": os.getenv("DB_USER", ""),
        "DB_PASSWORD": os.getenv("DB_PASSWORD", ""),
        "DB_TRUSTED_CONNECTION": os.getenv("DB_TRUSTED_CONNECTION", "yes"),
        "DB_TRUST_SERVER_CERTIFICATE": os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes"),
        "ADMIN_USERNAME": os.getenv("ADMIN_USERNAME", "admin"),
        "ADMIN_PASSWORD": os.getenv("ADMIN_PASSWORD", "admin123"),
        "AUTH_STORE_PATH": os.getenv("AUTH_STORE_PATH", ""),
        "APP_BASE_URL": os.getenv("APP_BASE_URL", "http://127.0.0.1:5000"),
        "EMAIL_TOKEN_SALT": os.getenv("EMAIL_TOKEN_SALT", "email-verify-salt"),
        "EMAIL_TOKEN_MAX_AGE_SECONDS": os.getenv("EMAIL_TOKEN_MAX_AGE_SECONDS", "86400"),
        "SMTP_HOST": os.getenv("SMTP_HOST", ""),
        "SMTP_PORT": os.getenv("SMTP_PORT", "587"),
        "SMTP_USERNAME": os.getenv("SMTP_USERNAME", ""),
        "SMTP_PASSWORD": os.getenv("SMTP_PASSWORD", ""),
        "SMTP_FROM_EMAIL": os.getenv("SMTP_FROM_EMAIL", ""),
        "SMTP_USE_TLS": os.getenv("SMTP_USE_TLS", "yes"),
        "POWERBI_DASHBOARD_URL": os.getenv("POWERBI_DASHBOARD_URL", ""),
        "POWERBI_HISTORIQUE_URL": os.getenv("POWERBI_HISTORIQUE_URL", ""),
        "POWERBI_PREVISIONNEL_URL": os.getenv("POWERBI_PREVISIONNEL_URL", ""),
        "POWERBI_PAGES": os.getenv("POWERBI_PAGES", ""),
    }
