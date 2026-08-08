import os

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth_utils import create_access_token, get_user_from_token, hash_password, verify_password
from database import get_db
from models import User


router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="未提供登录凭证")
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="登录凭证格式错误")
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="登录凭证为空")
    return token


def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "created_at": str(user.created_at) if user.created_at else None,
    }


@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    registration_mode = os.environ.get("REGISTRATION_MODE", "open").strip().lower()
    if registration_mode == "disabled":
        raise HTTPException(status_code=403, detail="当前站点已关闭注册")
    if registration_mode == "first_user" and db.query(User.id).first():
        raise HTTPException(status_code=403, detail="管理员账号已创建，当前站点已关闭注册")

    username = data.username.strip()
    password = data.password.strip()
    if len(username) < 3:
        raise HTTPException(status_code=400, detail="用户名至少需要 3 个字符")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="密码至少需要 6 个字符")
    exists = db.query(User).filter(User.username == username).first()
    if exists:
        raise HTTPException(status_code=400, detail="该用户名已存在")

    user = User(username=username, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user)
    return {"token": token, "user": user_to_dict(user)}


@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    username = data.username.strip()
    password = data.password.strip()
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = create_access_token(user)
    return {"token": token, "user": user_to_dict(user)}


@router.get("/me")
def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    token = _extract_bearer_token(authorization)
    user = get_user_from_token(db, token)
    return {"user": user_to_dict(user)}
