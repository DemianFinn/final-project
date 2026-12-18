from app.repositories.resources import ResourceRepository
from app.errors import ForbiddenError, NotFoundError
from app.schemas import Pagination, ResourceList, ResourceResponse
from datetime import datetime, time, timedelta, timezone
from app.schemas import AvailabilityResponse, AvailabilitySlot

class ResourceService:
    def __init__(self, repository: ResourceRepository):
        self.repository = repository

    async def create(self, payload, user):
        if user.role != "admin":
            raise ForbiddenError("Недостаточно прав")

        resource = await self.repository.create(
            payload.model_dump()
        )

        await self.repository.session.commit()

        return resource

    async def get(self, resource_id):
        resource = await self.repository.get_by_id(resource_id)

        if resource is None:
            raise NotFoundError("Переговорка не найдена")

        return resource

    async def list_resources(self, limit, offset, is_active):
        limit = min(limit, 100)

        resources, total = await self.repository.list_all(
            limit, offset, is_active
        )

        return ResourceList(
            data=[
                ResourceResponse.model_validate(resource)
                for resource in resources
            ],
            pagination=Pagination(
                total=total,
                limit=limit,
                offset=offset,
                has_more=offset + limit < total
            )
        )
    async def availability(self, resource_id, day):
        await self.get(resource_id)

        msk = timezone(timedelta(hours=3))

        starts_at = datetime.combine(
            day, time.min, tzinfo=msk
        )

        ends_at = starts_at + timedelta(days=1)

        bookings = await self.repository.get_booked_intervals(
            resource_id, starts_at, ends_at
        )

        slots = []
        current = starts_at

        for booking in bookings:
            booked_start = max(starts_at, booking.starts_at)
            booked_end = min(ends_at, booking.ends_at)

            if current < booked_start:
                slots.append(
                    AvailabilitySlot(
                        starts_at=current,
                        ends_at=booked_start
                    )
                )

            current = max(current, booked_end)

        if current < ends_at:
            slots.append(
                AvailabilitySlot(
                    starts_at=current,
                    ends_at=ends_at
                )
            )

        return AvailabilityResponse(
            resource_id=resource_id,
            date=day,
            slots=slots
        )