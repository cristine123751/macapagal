from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field

RequestStatus = Literal["Pending", "Processing", "Approved", "Ready for Pickup"]


class ResidentRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)
    mobile: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=255)


class ResidentResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    mobile: str | None
    address: str | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    account_type: str
    role: str


class DocumentRequestBase(BaseModel):
    resident_id: int = Field(gt=0, examples=[1])
    document_type: str = Field(min_length=2, max_length=80, examples=["Barangay Clearance"])
    purpose: str | None = Field(default=None, max_length=255, examples=["Employment"])
    contact: str | None = Field(default=None, max_length=30, examples=["09171234567"])
    note: str | None = Field(default=None, examples=["Urgent request for job application."])
    status: RequestStatus = "Pending"


class DocumentRequestCreate(DocumentRequestBase):
    pass


class DocumentRequestReplace(DocumentRequestBase):
    pass


class DocumentRequestUpdate(BaseModel):
    document_type: str | None = Field(default=None, min_length=2, max_length=80)
    purpose: str | None = Field(default=None, max_length=255)
    contact: str | None = Field(default=None, max_length=30)
    note: str | None = None
    status: RequestStatus | None = None


class DocumentRequestResponse(DocumentRequestBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ComplaintResponse(BaseModel):
    id: int
    case_id: str
    resident_id: int | None
    complainant: str
    category: str
    place: str | None
    incident_date: date | None
    contact: str | None
    details: str | None
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AnnouncementResponse(BaseModel):
    id: int
    title: str
    category: str
    content: str | None
    author: str
    status: str
    published_at: datetime
    model_config = ConfigDict(from_attributes=True)


class BarangayOfficialResponse(BaseModel):
    id: int
    full_name: str
    position: str
    group_type: str
    bio: str | None
    photo_filename: str | None
    display_order: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
