import os
from typing import Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'data.db')}")

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "image-agent-secret-key-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = int(os.getenv("JWT_EXPIRATION_MINUTES", "480"))

REQUERY_TTL_SECONDS = int(os.getenv("REQUERY_TTL_SECONDS", "1800"))

LLM_CONFIG = {
    "provider": os.getenv("LLM_PROVIDER", "openai"),
    "api_key": os.getenv("LLM_API_KEY", ""),
    "model": os.getenv("LLM_MODEL", "gpt-4o"),
    "base_url": os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
    "temperature": float(os.getenv("LLM_TEMPERATURE", "0.1")),
    "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "4096")),
    "vision_model": os.getenv("LLM_VISION_MODEL", "gpt-4o"),
    "embedding_model": os.getenv("LLM_EMBEDDING_MODEL", "text-embedding-3-small"),
}

AGENT_PROMPT_DIR = os.path.join(BASE_DIR, "agents", "prompts")

SUPPORTED_FILE_TYPES = {
    "image": [".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"],
    "pdf": [".pdf"],
}

MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50"))

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
