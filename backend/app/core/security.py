"""app/core/security.py —— 密码哈希（bcrypt）与 JWT 令牌。"""
from __future__ import annotations

import base64
import hashlib
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def hash_password(password: str) -> str:
    """bcrypt 哈希，盐内嵌在结果串中。"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """校验明文密码与哈希是否匹配。"""
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, username: str) -> str:
    """签发 JWT 访问令牌。"""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": str(user_id), "username": username, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict | None:
    """解析 JWT，失败返回 None。"""
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None


# ---------- 模型 API Key 加解密（Fernet 对称加密）----------
def _fernet() -> Fernet:
    """Fernet 实例；未配置主密钥时从 JWT_SECRET 稳定派生（仅开发环境）。"""
    if settings.llm_key_master_key:
        return Fernet(settings.llm_key_master_key.encode("utf-8"))
    digest = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plain: str | None) -> str | None:
    """明文 → Fernet 密文；空值返回 None（本地模型可不填 Key）。"""
    if not plain:
        return None
    return _fernet().encrypt(plain.encode("utf-8")).decode("utf-8")


def decrypt_secret(cipher: str | None) -> str | None:
    """Fernet 密文 → 明文；密钥不匹配或密文损坏返回 None。"""
    if not cipher:
        return None
    try:
        return _fernet().decrypt(cipher.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        return None


def mask_secret(plain: str | None) -> str:
    """脱敏：只回显后 4 位，绝不把完整 Key 返回给前端。"""
    if not plain:
        return ""
    if len(plain) <= 4:
        return "****"
    return "****" + plain[-4:]
