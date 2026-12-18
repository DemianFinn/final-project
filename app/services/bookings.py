import hashlib
import json

from datetime import datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError

from app.errors import (
    ConflictError,
    BookingValidationError,
    ForbiddenError,
    NotFoundError,
    InvalidRequestError
)

from app.schemas import BookingResponse, BookingList, Pagination


class BookingService:
    def __init__(self, repository, resources):
        self.repository = repository
        self.resources = resources

    async def create(self, payload, user, key):
        session = self.repository.session

        body = json.dumps(
            payload.model_dump(mode="json"),
            sort_keys=True
        )

        request_hash = hashlib.sha256(body.encode()).hexdigest()

        await self.repository.lock_user(user.id)

        existing = await self.repository.get_by_key(user.id, key)

        if existing is not None:
            if existing.request_hash != request_hash:
                raise ConflictError(
                    "IDEMPOTENCY_MISMATCH",
                    "Ключ уже использован для другого запроса"
                )

            response = BookingResponse.model_validate(
                existing.response_snapshot
            )
            await session.commit()
            return response

        now = datetime.now(timezone.utc)

        duration = payload.ends_at - payload.starts_at

        if duration < timedelta(minutes=15):
            raise BookingValidationError(
                "Минимальная длительность — 15 минут",
                "ends_at"
            )

        if duration > timedelta(hours=8):
            raise BookingValidationError(
                "Максимальная длительность — 8 часов",
                "ends_at"
            )

        if payload.starts_at <= now:
            raise BookingValidationError(
                "Нельзя бронировать прошедшее время",
                "starts_at"
            )

        start = payload.starts_at

        if start.minute % 15 != 0 or start.second or start.microsecond:
            raise BookingValidationError(
                "Начало должно быть кратно 15 минутам",
                "starts_at"
            )

        resource = await self.resources.get_by_id(payload.resource_id)

        if resource is None:
            raise NotFoundError("Переговорка не найдена")

        if not resource.is_active:
            raise ConflictError(
                "RESOURCE_INACTIVE",
                "Переговорка неактивна"
            )

        # Временная проверка до подключения календаря
        msk = timezone(timedelta(hours=3))

        if start.astimezone(msk).weekday() >= 5:
            raise BookingValidationError(
                "Нерабочий день",
                "starts_at",
                "NON_WORKING_DAY"
            )

        active = await self.repository.count_active(user.id, now)

        if active >= 5:
            raise ConflictError(
                "BOOKING_LIMIT_REACHED",
                "Достигнут лимит активных броней"
            )

        overlap = await self.repository.has_overlap(
            payload.resource_id,
            payload.starts_at,
            payload.ends_at
        )

        if overlap:
            raise ConflictError(
                "SLOT_TAKEN",
                "Это время уже занято"
            )

        try:
            booking = await self.repository.create({
                **payload.model_dump(),
                "user_id": user.id,
                "status": "pending",
                "calendar_data_stale": True,
                "idempotency_key": key,
                "request_hash": request_hash
            })

            response = BookingResponse.model_validate(booking)

            booking.response_snapshot = response.model_dump(mode="json")

            await session.commit()

            return response

        except IntegrityError as exc:
            await session.rollback()

            if getattr(exc.orig, "sqlstate", None) == "23P01":
                raise ConflictError(
                    "SLOT_TAKEN",
                    "Это время уже занято"
                ) from exc

            raise

    async def get(self, booking_id, user, lock=False):
        booking = await self.repository.get_by_id(
            booking_id, lock=lock
        )

        if booking is None:
            raise NotFoundError("Бронь не найдена")

        if booking.user_id != user.id:
            raise ForbiddenError("Это чужая бронь")

        return booking

    async def confirm(self, booking_id, user):
        booking = await self.get(booking_id, user, lock=True)

        if booking.status != "pending":
            raise ConflictError(
                "INVALID_STATE",
                "Бронь нельзя подтвердить"
            )

        booking.status = "confirmed"

        await self.repository.session.commit()

        return booking

    async def cancel(self, booking_id, user):
        booking = await self.get(booking_id, user, lock=True)

        if booking.status == "cancelled":
            raise ConflictError(
                "INVALID_STATE",
                "Бронь уже отменена"
            )

        booking.status = "cancelled"

        await self.repository.session.commit()

        return booking

    async def list_bookings(
        self, user, limit, offset,
        resource_id, booking_status,
        date_from, date_to, sort
    ):
        allowed_sorts = (
            "starts_at",
            "-starts_at",
            "created_at",
            "-created_at"
        )

        if sort not in allowed_sorts:
            raise InvalidRequestError(
                "Недопустимое поле сортировки"
            )

        limit = min(limit, 100)

        bookings, total = await self.repository.list_all(
            user.id, limit, offset,
            resource_id, booking_status,
            date_from, date_to, sort
        )

        return BookingList(
            data=[
                BookingResponse.model_validate(booking)
                for booking in bookings
            ],
            pagination=Pagination(
                total=total,
                limit=limit,
                offset=offset,
                has_more=offset + limit < total
            )
        )