import os
import uuid
import hashlib
from typing import Optional, Tuple

from ..config import UPLOAD_DIR, SUPPORTED_FILE_TYPES, MAX_UPLOAD_SIZE_MB


def get_file_extension(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def is_supported_file(filename: str) -> bool:
    ext = get_file_extension(filename)
    for file_type, extensions in SUPPORTED_FILE_TYPES.items():
        if ext in extensions:
            return True
    return False


def get_file_type(filename: str) -> Optional[str]:
    ext = get_file_extension(filename)
    for file_type, extensions in SUPPORTED_FILE_TYPES.items():
        if ext in extensions:
            return file_type
    return None


def generate_file_id(original_name: str) -> str:
    unique = uuid.uuid4().hex[:12]
    ext = get_file_extension(original_name)
    return f"{unique}{ext}"


def save_upload_file(file_content: bytes, original_name: str) -> Tuple[str, str]:
    file_id = generate_file_id(original_name)
    file_path = os.path.join(UPLOAD_DIR, file_id)
    with open(file_path, "wb") as f:
        f.write(file_content)
    return file_id, file_path


def validate_file_size(file_content: bytes) -> bool:
    size_mb = len(file_content) / (1024 * 1024)
    return size_mb <= MAX_UPLOAD_SIZE_MB


def compute_file_hash(file_path: str) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(8192):
            hasher.update(chunk)
    return hasher.hexdigest()
