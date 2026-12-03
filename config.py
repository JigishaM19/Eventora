import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


class Config:
    APP_NAME = os.getenv("APP_NAME", "EventSphere")
    APP_ENV = os.getenv("APP_ENV", "development")

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "development-secret-key"
    )

    BCRYPT_ROUNDS = int(
        os.getenv("BCRYPT_ROUNDS", "12")
    )

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "sqlite:///eventsphere.db"
    )

    DB_PATH = BASE_DIR / "eventsphere.db"

    SMTP_SERVER = os.getenv(
        "SMTP_SERVER", "smtp.gmail.com"
    )
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

    SMTP_USE_TLS = os.getenv(
        "SMTP_USE_TLS", "True"
    ).lower() in ("true", "1", "yes")

    EMAIL_FROM = os.getenv(
        "EMAIL_FROM", "noreply@eventsphere.local"
    )

    ASSETS_DIR = BASE_DIR / "assets"
    GENERATED_DIR = BASE_DIR / "generated"
    TICKETS_DIR = GENERATED_DIR / "tickets"
    REPORTS_DIR = GENERATED_DIR / "reports"

    for folder in (
        ASSETS_DIR,
        GENERATED_DIR,
        TICKETS_DIR,
        REPORTS_DIR
    ):
        folder.mkdir(parents=True, exist_ok=True)


config = Config()
