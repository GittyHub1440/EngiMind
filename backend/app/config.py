import os
from sqlalchemy import URL
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

class Config:

    BASE_DIR = Path(__file__).resolve().parents[2]

    UPLOAD_FOLDER = str(BASE_DIR / "uploads")

    MAX_CONTENT_LENGTH = 20 * 1024 * 1024

    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-key")

    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "engimind")
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False