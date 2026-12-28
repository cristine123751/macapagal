from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import models, schemas
from app.database import get_db
from app.security import (
    AuthPrincipal,
    create_access_token,
    get_current_principal,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


@router.post("/register", response_model=schemas.ResidentResponse, status_code=status.HTTP_201_CREATED)
def register_resident(data: schemas.ResidentRegister, db: Session = Depends(get_db)):
    if db.scalar(select(models.Resident).where(models.Resident.email == data.email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")
    resident = models.Resident(
        full_name=data.full_name.strip(),
        email=data.email,
        mobile=data.mobile,
        address=data.address,
        password_hash=hash_password(data.password),
    )
    db.add(resident)
    db.commit()
    db.refresh(resident)
    return resident


@router.post("/token", response_model=schemas.TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # Resident login uses email; Staff login uses staff_id
    resident = db.scalar(select(models.Resident).where(models.Resident.email == form_data.username))
    if resident and verify_password(form_data.password, resident.password_hash):
        return {
            "access_token": create_access_token("resident", resident.id, "resident"),
            "token_type": "bearer",
            "account_type": "resident",
            "role": "resident",
        }

    staff = db.scalar(select(models.Staff).where(models.Staff.staff_id == form_data.username))
    if staff and verify_password(form_data.password, staff.password_hash):
        return {
            "access_token": create_access_token("staff", staff.id, staff.role),
            "token_type": "bearer",
            "account_type": "staff",
            "role": staff.role,
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.get("/me")
def me(principal: AuthPrincipal = Depends(get_current_principal)):
    return {
        "account_type": principal.subject_type,
        "id": principal.id,
        "role": principal.role,
        "full_name": principal.display_name,
    }
