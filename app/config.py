"""Application configuration classes for Medicine Finder."""

import os


class Config:
    """Base configuration loaded from environment variables with safe defaults."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-medicine-finder-secret-key")
    DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"
    WTF_CSRF_ENABLED = True
    LOW_STOCK_THRESHOLD = 10
    EXPIRY_SOON_DAYS = 90


class TestingConfig(Config):
    """Configuration used during automated pytest runs."""

    TESTING = True
    WTF_CSRF_ENABLED = False
