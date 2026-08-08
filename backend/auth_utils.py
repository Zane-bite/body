import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import User


TOKEN_EXPIRE_SECONDS = 7 * 24 * 60 * 60


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    ).hex()
    return f"{salt}${hashed}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        salt, stored_hash = password_hash.split("$", 1)
    except ValueError:
        return False
    candidate = hash_password(password, salt).split("$", 1)[1]
    return hmac.compare_digest(candidate, stored_hash)


def _get_secret_key() -> str:
    return os.environ.get("AUTH_SECRET", "dev-auth-secret-change-me")


def create_access_token(user: User) -> str:
    payload = {
        "user_id": user.id,
        "username": user.username,
        "exp": int(time.time()) + TOKEN_EXPIRE_SECONDS,
    }
    payload_raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    payload_part = _b64url_encode(payload_raw)
    sign_part = hmac.new(
        _get_secret_key().encode("utf-8"),
        payload_part.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    return f"{payload_part}.{_b64url_encode(sign_part)}"


def decode_access_token(token: str) -> dict:
    try:
        payload_part, sign_part = token.split(".", 1)
    except ValueError:
        raise HTTPException(status_code=401, detail="登录令牌格式无效")

    expected = hmac.new(
        _get_secret_key().encode("utf-8"),
        payload_part.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(_b64url_encode(expected), sign_part):
        raise HTTPException(status_code=401, detail="登录令牌校验失败")

    try:
        payload = json.loads(_b64url_decode(payload_part).decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=401, detail="登录令牌内容无效")

    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=401, detail="登录状态已过期，请重新登录")
    return payload


def get_user_from_token(db: Session, token: str) -> User:
    payload = decode_access_token(token)
    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="登录令牌缺少用户信息")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="当前用户不存在，请重新登录")
    return user
