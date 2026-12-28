from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import models, schemas
from app.database import get_db
from app.security import AuthPrincipal, get_current_principal

router = APIRouter(prefix="/api/v1", tags=["Extensions"])


@router.get("/complaints", response_model=list[schemas.ComplaintResponse])
def list_complaints(
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
):
    stmt = select(models.Complaint)
    if principal.subject_type == "resident":
        stmt = stmt.where(models.Complaint.resident_id == principal.id)
    return list(db.scalars(stmt.order_by(models.Complaint.id.desc())).all())


@router.get("/announcements", response_model=list[schemas.AnnouncementResponse])
def list_announcements(
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
):
    return list(db.scalars(select(models.Announcement).order_by(models.Announcement.published_at.desc())).all())


@router.get("/barangay-officials", response_model=list[schemas.BarangayOfficialResponse])
def list_officials(
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
):
    stmt = select(models.BarangayOfficial).order_by(models.BarangayOfficial.display_order, models.BarangayOfficial.id)
    return list(db.scalars(stmt).all())
