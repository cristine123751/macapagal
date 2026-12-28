from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app import models, schemas
from app.database import get_db
from app.security import AuthPrincipal, get_current_principal, require_staff

router = APIRouter(prefix="/api/v1/document-requests", tags=["Document Requests"])


def _log_activity(db: Session, staff_name: str, action: str, record_ref: str, result: str) -> None:
    db.add(
        models.ActivityLog(
            staff_name=staff_name,
            action=action,
            record_ref=record_ref,
            result=result,
        )
    )


@router.post("", response_model=schemas.DocumentRequestResponse, status_code=status.HTTP_201_CREATED)
def create_request(
    data: schemas.DocumentRequestCreate,
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
):
    payload = data.model_dump()
    if principal.subject_type == "resident":
        payload["resident_id"] = principal.id
        payload["status"] = "Pending"
    else:
        resident = db.scalar(select(models.Resident).where(models.Resident.id == data.resident_id))
        if not resident:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resident not found.")

    item = models.DocumentRequest(**payload)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("", response_model=list[schemas.DocumentRequestResponse])
def list_requests(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    resident_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, min_length=1),
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
):
    stmt = select(models.DocumentRequest)
    if principal.subject_type == "resident":
        stmt = stmt.where(models.DocumentRequest.resident_id == principal.id)
    elif resident_id is not None:
        stmt = stmt.where(models.DocumentRequest.resident_id == resident_id)

    if status_filter:
        stmt = stmt.where(models.DocumentRequest.status.ilike(status_filter))
    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                models.DocumentRequest.document_type.ilike(pattern),
                models.DocumentRequest.purpose.ilike(pattern),
                models.DocumentRequest.note.ilike(pattern),
            )
        )
    stmt = stmt.order_by(models.DocumentRequest.id.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


@router.get("/{request_id}", response_model=schemas.DocumentRequestResponse)
def get_request(
    request_id: int,
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(get_current_principal),
):
    item = db.scalar(select(models.DocumentRequest).where(models.DocumentRequest.id == request_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document request not found.")
    if principal.subject_type == "resident" and item.resident_id != principal.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your document request.")
    return item


@router.put("/{request_id}", response_model=schemas.DocumentRequestResponse)
def replace_request(
    request_id: int,
    data: schemas.DocumentRequestReplace,
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(require_staff),
):
    item = db.scalar(select(models.DocumentRequest).where(models.DocumentRequest.id == request_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document request not found.")
    for field, value in data.model_dump().items():
        setattr(item, field, value)
    _log_activity(db, principal.display_name, "PUT document_request", str(item.id), item.status)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/{request_id}", response_model=schemas.DocumentRequestResponse)
def update_request(
    request_id: int,
    data: schemas.DocumentRequestUpdate,
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(require_staff),
):
    item = db.scalar(select(models.DocumentRequest).where(models.DocumentRequest.id == request_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document request not found.")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    _log_activity(db, principal.display_name, "PATCH document_request", str(item.id), item.status)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_request(
    request_id: int,
    db: Session = Depends(get_db),
    principal: AuthPrincipal = Depends(require_staff),
):
    item = db.scalar(select(models.DocumentRequest).where(models.DocumentRequest.id == request_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document request not found.")
    _log_activity(db, principal.display_name, "DELETE document_request", str(item.id), "Deleted")
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
