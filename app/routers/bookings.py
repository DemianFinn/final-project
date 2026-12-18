from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Path, Response
from pydantic import AwareDatetime

from app.dependencies import get_current_user, get_booking_service

from app.schemas import (
    CreateBookingRequest,
    BookingResponse,
    BookingList,
    BookingStatus
)


router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingResponse, status_code=201)
async def create_booking(
    payload: CreateBookingRequest,
    response: Response,
    key: UUID = Header(alias="Idempotency-Key"),
    user=Depends(get_current_user),
    service=Depends(get_booking_service)
):
    booking = await service.create(payload, user, str(key))

    response.headers["Location"] = f"/api/v1/bookings/{booking.id}"

    return booking


@router.get("", response_model=BookingList)
async def list_bookings(
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0),
    resource_id: int | None = None,
    booking_status: BookingStatus | None = Query(None, alias="status"),
    date_from: AwareDatetime | None = Query(None, alias="from"),
    date_to: AwareDatetime | None = Query(None, alias="to"),
    sort: str = "starts_at",
    user=Depends(get_current_user),
    service=Depends(get_booking_service)
):
    return await service.list_bookings(
        user, limit, offset,
        resource_id, booking_status,
        date_from, date_to, sort
    )


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(
    booking_id: int = Path(ge=1),
    user=Depends(get_current_user),
    service=Depends(get_booking_service)
):
    return await service.get(booking_id, user)


@router.post("/{booking_id}/confirm", response_model=BookingResponse)
async def confirm_booking(
    booking_id: int = Path(ge=1),
    user=Depends(get_current_user),
    service=Depends(get_booking_service)
):
    return await service.confirm(booking_id, user)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: int = Path(ge=1),
    user=Depends(get_current_user),
    service=Depends(get_booking_service)
):
    return await service.cancel(booking_id, user)