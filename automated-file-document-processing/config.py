import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-before-deployment")
    DATABASE = os.getenv("DATABASE_PATH", str(BASE_DIR / "instance" / "files.sqlite"))
    INBOX_DIR = os.getenv("INBOX_DIR", str(BASE_DIR / "storage" / "inbox"))
    ORGANIZED_DIR = os.getenv("ORGANIZED_DIR", str(BASE_DIR / "storage" / "organized"))
