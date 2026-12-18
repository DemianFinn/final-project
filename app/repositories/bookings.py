from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Booking, User


ACTIVE_STATUSES = ("pending", "confirmed")


class BookingRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def lock_user(self, user_id):
        await self.session.execute(
            select(User.id)
            .where(User.id == user_id)
            .with_for_update()
        )

    async def create(self, data):
        booking = Booking(**data)
        self.session.add(booking)

        await self.session.flush()
        await self.session.refresh(booking)

        return booking

    async def get_by_id(self, booking_id, lock=False):
        query = select(Booking).where(
            Booking.id == booking_id
        )

        if lock:
            query = query.with_for_update()

        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_key(self, user_id, key):
        result = await self.session.execute(
            select(Booking).where(
                Booking.user_id == user_id,
                Booking.idempotency_key == key
            )
        )

        return result.scalar_one_or_none()

    async def count_active(self, user_id, now):
        result = await self.session.scalar(
            select(func.count())
            .select_from(Booking)
            .where(
                Booking.user_id == user_id,
                Booking.status.in_(ACTIVE_STATUSES),
                Booking.ends_at > now
            )
        )

        return result or 0

    async def has_overlap(self, resource_id, starts_at, ends_at):
        result = await self.session.execute(
            select(Booking.id).where(
                Booking.resource_id == resource_id,
                Booking.status.in_(ACTIVE_STATUSES),
                Booking.starts_at < ends_at,
                Booking.ends_at > starts_at
            ).limit(1)
        )

        return result.scalar_one_or_none() is not None

    async def list_all(
        self, user_id, limit, offset,
        resource_id, booking_status,
        date_from, date_to, sort
    ):
        query = select(Booking).where(
            Booking.user_id == user_id
        )

        if resource_id is not None:
            query = query.where(
                Booking.resource_id == resource_id
            )

        if booking_status is not None:
            query = query.where(
                Booking.status == booking_status
            )

        if date_from is not None:
            query = query.where(
                Booking.starts_at >= date_from
            )

        if date_to is not None:
            query = query.where(
                Booking.starts_at < date_to
            )

        total = await self.session.scalar(
            select(func.count()).select_from(query.subquery())
        ) or 0

        column = {
            "starts_at": Booking.starts_at,
            "created_at": Booking.created_at
        }[sort.lstrip("-")]

        ordering = column.desc() if sort.startswith("-") else column.asc()

        result = await self.session.execute(
            query.order_by(ordering, Booking.id)
            .limit(limit)
            .offset(offset)
        )

        return list(result.scalars().all()), total