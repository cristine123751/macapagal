from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import Resident, Staff

password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


@dataclass
class AuthPrincipal:
    subject_type: str  # "resident" or "staff"
    id: int
    role: str
    display_name: str


def hash_password(plain_password: str) -> str:
    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(subject_type: str, subject_id: int, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": f"{subject_type}:{subject_id}", "role": role, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def get_current_principal(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> AuthPrincipal:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        sub = str(payload.get("sub", ""))
        subject_type, raw_id = sub.split(":", 1)
        subject_id = int(raw_id)
    except (jwt.InvalidTokenError, ValueError):
        raise exc

    if subject_type == "resident":
        resident = db.scalar(select(Resident).where(Resident.id == subject_id))
        if not resident:
            raise exc
        return AuthPrincipal("resident", resident.id, "resident", resident.full_name)

    if subject_type == "staff":
        staff = db.scalar(select(Staff).where(Staff.id == subject_id))
        if not staff:
            raise exc
        return AuthPrincipal("staff", staff.id, staff.role, staff.full_name)

    raise exc


def require_staff(principal: AuthPrincipal = Depends(get_current_principal)) -> AuthPrincipal:
    if principal.subject_type != "staff":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff or admin privileges required.",
        )
    return principal
