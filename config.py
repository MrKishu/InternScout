import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    ENV = os.getenv("FLASK_ENV", "production")
    DEBUG = False  # never on by default
    SECRET_KEY = os.getenv("SECRET_KEY", "")
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    DB_POOL_MAX = int(os.getenv("DB_POOL_MAX", "3"))  # small: serverless friendly
    APP_NAME = os.getenv("APP_NAME", "InternScout")  # easy to rename later


class TestConfig(Config):
    TESTING = True
    DATABASE_URL = ""
