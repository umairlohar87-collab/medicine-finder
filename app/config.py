"""Application configuration classes for Medicine Finder."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env before Config class attributes read os.environ at import time
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)


class Config:
    """Base configuration loaded from environment variables with safe defaults."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-medicine-finder-secret-key")
    DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"
    WTF_CSRF_ENABLED = True

    # Business rules
    LOW_STOCK_THRESHOLD = int(os.environ.get("LOW_STOCK_THRESHOLD", "10"))
    EXPIRY_SOON_DAYS = int(os.environ.get("EXPIRY_SOON_DAYS", "30"))

    # MySQL configuration
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "medicine_finder")


class TestingConfig(Config):
    """Configuration used during automated pytest runs."""

    TESTING = True
    WTF_CSRF_ENABLED = False
