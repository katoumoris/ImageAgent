import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Optional

from jose import jwt
from sqlalchemy.orm import Session

from ..config import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_EXPIRATION_MINUTES
from ..core.enums import UserRole
from ..core.exceptions import AuthenticationException, AuthorizationException
from ..models.user import User

logger = __import__("logging").getLogger(__name__)


def hash_password(password: str) -> str:
    salt = "image_agent_salt_v1"
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    return hash_password(password) == password_hash


def create_token(user_id: str, username: str, role: str) -> str:
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRATION_MINUTES),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise AuthenticationException("Token expired")
    except jwt.InvalidTokenError:
        raise AuthenticationException("Invalid token")


def authenticate_user(db: Session, username: str, password: str) -> Optional[dict]:
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        return None
    token = create_token(str(user.id), user.username, user.role.value)
    return {
        "user_id": str(user.id),
        "username": user.username,
        "role": user.role.value,
        "display_name": user.display_name,
        "token": token,
    }


def create_user(
    db: Session,
    username: str,
    password: str,
    role: str = UserRole.VIEWER.value,
    display_name: str = "",
    email: str = "",
) -> User:
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        raise ValueError(f"User '{username}' already exists")

    user = User(
        username=username,
        password_hash=hash_password(password),
        role=UserRole(role),
        display_name=display_name or username,
        email=email,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def require_role(token_data: dict, allowed_roles: list):
    if token_data.get("role") not in allowed_roles:
        raise AuthorizationException(
            f"Role '{token_data.get('role')}' not in allowed roles: {allowed_roles}"
        )


def seed_default_users(db: Session):
    existing = db.query(User).first()
    if existing:
        return

    default_users = [
        {"username": "admin", "password": "admin123", "role": UserRole.ADMIN.value, "display_name": "Administrator"},
        {"username": "dev", "password": "dev123", "role": UserRole.DEV.value, "display_name": "Developer"},
        {"username": "viewer", "password": "viewer123", "role": UserRole.VIEWER.value, "display_name": "Viewer"},
    ]

    for u in default_users:
        create_user(db, **u)

    logger.info("Default users seeded successfully")
