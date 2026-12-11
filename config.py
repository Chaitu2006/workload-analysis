import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Application configuration settings."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-public-service-workload-key")
    DATABASE_PATH = os.path.join(BASE_DIR, "instance", "workload_assistant.db")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    SAMPLE_DATA_PATH = os.path.join(BASE_DIR, "data", "sample_workload.csv")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB max upload size
    ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}

    # Optional AI API Keys (configured via .env or UI request)
    HF_API_TOKEN = os.environ.get("HF_API_TOKEN", "")
    HF_MODEL_ID = os.environ.get("HF_MODEL_ID", "google/flan-t5-base")
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
