import hashlib
import os
import time
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import bcrypt
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from backend.database.database import get_db
from backend.models.models import User

SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key-change-in-production-12345")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)
_SUPABASE_JWT_CACHE: Dict[str, Tuple[float, str, str]] = {}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8")[:72],
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8")[:72], salt).decode("utf-8")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user_optional(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    auth_header = request.headers.get("authorization")
    if not auth_header:
        return None
    if not token or not token.strip() or not auth_header.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 1. Try local HS256 JWT
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalars().first()
            if user:
                return user
    except JWTError:
        pass

    # 2. Try Supabase Auth JWT verification via GoTrue /auth/v1/user (short-TTL cache <= 60s)
    token_digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now_ts = time.time()
    cached = _SUPABASE_JWT_CACHE.get(token_digest)
    if cached and cached[0] > now_ts:
        _, sb_id, sb_email = cached
        existing = (await db.execute(select(User).where(User.id == sb_id))).scalars().first()
        if existing:
            return existing

    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    supabase_anon = os.getenv("SUPABASE_ANON_KEY", "").strip()
    if supabase_url and supabase_anon:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{supabase_url}/auth/v1/user",
                    headers={"apikey": supabase_anon, "Authorization": f"Bearer {token}"},
                )
                if resp.status_code == 200:
                    sb_user = resp.json()
                    sb_id = sb_user.get("id")
                    sb_email = sb_user.get("email")
                    if sb_id and sb_email:
                        unverified_exp = now_ts + 60.0
                        try:
                            claims = jwt.get_unverified_claims(token)
                            if isinstance(claims.get("exp"), (int, float)):
                                unverified_exp = min(unverified_exp, float(claims["exp"]))
                        except Exception:
                            pass
                        if unverified_exp > now_ts:
                            _SUPABASE_JWT_CACHE[token_digest] = (unverified_exp, sb_id, sb_email)
                        existing = (await db.execute(select(User).where(User.id == sb_id))).scalars().first()
                        if not existing:
                            existing = User(id=sb_id, email=sb_email, password_hash="supabase_auth")
                            db.add(existing)
                            await db.commit()
                            await db.refresh(existing)
                        return existing
        except Exception:
            pass

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

async def get_current_user(
    user: Optional[User] = Depends(get_current_user_optional)
) -> User:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
