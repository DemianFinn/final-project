from datetime import date as Date
from pydantic import AwareDatetime
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class TokenRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class CreateResourceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(ge=1, le=500)
    is_active: bool = True


class ResourceResponse(BaseModel):
    id: int
    name: str
    capacity: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Pagination(BaseModel):
    total: int
    limit: int
    offset: int
    has_more: bool


class ResourceList(BaseModel):
    data: list[ResourceResponse]
    pagination: Pagination

BookingStatus = Literal["pending", "confirmed", "cancelled"]


class CreateBookingRequest(BaseModel):
    resource_id: int = Field(ge=1)
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    comment: str | None = Field(default=None, max_length=500)


class BookingResponse(BaseModel):
    id: int
    resource_id: int
    user_id: int
    starts_at: datetime
    ends_at: datetime
    status: BookingStatus
    comment: str | None
    created_at: datetime
    calendar_data_stale: bool = False

    model_config = ConfigDict(from_attributes=True)


class BookingList(BaseModel):
    data: list[BookingResponse]
    pagination: Pagination

class AvailabilitySlot(BaseModel):
    starts_at: datetime
    ends_at: datetime


class AvailabilityResponse(BaseModel):
    resource_id: int
    date: Date
    slots: list[AvailabilitySlot]

EquipmentName = Literal[
    "projector",
    "whiteboard",
    "video_conference"
]


class CreateEquipmentRequest(BaseModel):
    name: EquipmentName


class EquipmentResponse(BaseModel):
    id: int
    resource_id: int
    name: EquipmentName

    model_config = ConfigDict(from_attributes=True)


class EquipmentList(BaseModel):
    data: list[EquipmentResponse]