from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..models.database import get_db
from ..services.auth_service import authenticate_user, create_user, decode_token, require_role
from ..core.enums import UserRole

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    role: str = UserRole.VIEWER.value
    display_name: str = ""
    email: str = ""


class TokenResponse(BaseModel):
    user_id: str
    username: str
    role: str
    display_name: str
    token: str


class UserInfoResponse(BaseModel):
    user_id: str
    username: str
    role: str
    display_name: str


def get_current_user(token: str = Depends(lambda: None)):
    async def _decode(authorization: str = ""):
        if not authorization:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization header")
        return decode_token(authorization)
    return _decode


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    result = authenticate_user(db, req.username, req.password)
    if result is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    return TokenResponse(**result)


@router.post("/register", response_model=TokenResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    try:
        user = create_user(
            db,
            username=req.username,
            password=req.password,
            role=req.role,
            display_name=req.display_name,
            email=req.email,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    from ..services.auth_service import create_token
    token = create_token(str(user.id), user.username, user.role.value)
    return TokenResponse(
        user_id=str(user.id),
        username=user.username,
        role=user.role.value,
        display_name=user.display_name,
        token=token,
    )


@router.get("/me", response_model=UserInfoResponse)
def get_me(authorization: str = Depends(lambda: None), db: Session = Depends(get_db)):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization header")
    token = authorization.replace("Bearer ", "")
    try:
        payload = decode_token(token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    from ..models.user import User
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserInfoResponse(
        user_id=str(user.id),
        username=user.username,
        role=user.role.value,
        display_name=user.display_name,
    )
