from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from app.models import Equipment, Resource


class EquipmentRepository:
    def __init__(self, session):
        self.session = session

    async def create(self, resource_id, name):
        query = (
            insert(Equipment)
            .values(resource_id=resource_id, name=name)
            .on_conflict_do_nothing(constraint="uq_resource_equipment")
            .returning(Equipment)
        )

        result = await self.session.execute(query)

        return result.scalar_one_or_none()

    async def list_equipment(self, resource_id):
        result = await self.session.execute(
            select(Equipment)
            .where(Equipment.resource_id == resource_id)
            .order_by(Equipment.id)
        )

        return list(result.scalars().all())

    async def filter_resources(self, name, limit, offset):
        query = (
            select(Resource)
            .join(Equipment, Equipment.resource_id == Resource.id)
            .where(Equipment.name == name)
        )

        total = (
            await self.session.scalar(
                select(func.count()).select_from(query.subquery())
            )
            or 0
        )

        result = await self.session.execute(
            query.order_by(Resource.id).limit(limit).offset(offset)
        )

        return list(result.scalars().all()), total
