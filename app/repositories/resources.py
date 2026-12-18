from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Resource, Booking


class ResourceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: dict):
        resource = Resource(**data)
        self.session.add(resource)

        await self.session.flush()
        await self.session.refresh(resource)

        return resource

    async def get_by_id(self, resource_id: int):
        return await self.session.get(Resource, resource_id)

    async def list_all(self, limit, offset, is_active):
        query = select(Resource)

        if is_active is not None:
            query = query.where(Resource.is_active == is_active)

        count_query = select(func.count()).select_from(
            query.subquery()
        )

        total = await self.session.scalar(count_query) or 0

        result = await self.session.execute(
            query.order_by(Resource.id)
            .limit(limit)
            .offset(offset)
        )

        return list(result.scalars().all()), total
    async def get_booked_intervals(
        self, resource_id, starts_at, ends_at
    ):
        result = await self.session.execute(
            select(Booking)
            .where(
                Booking.resource_id == resource_id,
                Booking.status.in_(("pending", "confirmed")),
                Booking.starts_at < ends_at,
                Booking.ends_at > starts_at
            )
            .order_by(Booking.starts_at)
        )

        return list(result.scalars().all())