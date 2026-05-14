import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.config import (
    BASE_DIR,
    UPLOAD_DIR,
    EXPORT_DIR,
    JWT_SECRET_KEY,
    JWT_ALGORITHM,
    JWT_EXPIRATION_MINUTES,
    LLM_CONFIG,
    SUPPORTED_FILE_TYPES,
    MAX_UPLOAD_SIZE_MB,
    ALLOWED_ORIGINS,
)


class TestConfig:

    def test_base_dir_is_set(self):
        assert BASE_DIR is not None
        assert os.path.isdir(BASE_DIR)

    def test_upload_dir_is_configured(self):
        assert UPLOAD_DIR is not None
        assert "uploads" in UPLOAD_DIR

    def test_export_dir_is_configured(self):
        assert EXPORT_DIR is not None
        assert "exports" in EXPORT_DIR

    def test_jwt_secret_key_exists(self):
        assert JWT_SECRET_KEY is not None
        assert len(JWT_SECRET_KEY) > 0

    def test_jwt_algorithm_is_valid(self):
        assert JWT_ALGORITHM == "HS256"

    def test_jwt_expiration_is_positive(self):
        assert JWT_EXPIRATION_MINUTES > 0

    def test_llm_config_has_required_keys(self):
        required_keys = ["provider", "api_key", "model", "base_url", "temperature", "max_tokens"]
        for key in required_keys:
            assert key in LLM_CONFIG, f"LLM_CONFIG missing key: {key}"

    def test_llm_config_default_model(self):
        assert LLM_CONFIG["model"] is not None

    def test_supported_file_types_contains_image(self):
        assert "image" in SUPPORTED_FILE_TYPES
        assert ".png" in SUPPORTED_FILE_TYPES["image"]
        assert ".jpg" in SUPPORTED_FILE_TYPES["image"]
        assert ".jpeg" in SUPPORTED_FILE_TYPES["image"]

    def test_supported_file_types_contains_pdf(self):
        assert "pdf" in SUPPORTED_FILE_TYPES
        assert ".pdf" in SUPPORTED_FILE_TYPES["pdf"]

    def test_max_upload_size_is_reasonable(self):
        assert MAX_UPLOAD_SIZE_MB > 0
        assert MAX_UPLOAD_SIZE_MB <= 100

    def test_allowed_origins_contains_localhost(self):
        origins = ALLOWED_ORIGINS if isinstance(ALLOWED_ORIGINS, list) else ALLOWED_ORIGINS.split(",")
        assert any("localhost:5173" in origin for origin in origins) or any("localhost:3000" in origin for origin in origins)
