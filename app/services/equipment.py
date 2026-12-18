from app.errors import ForbiddenError, NotFoundError, ConflictError

from app.schemas import (
    EquipmentList,
    EquipmentResponse,
    ResourceList,
    ResourceResponse,
    Pagination,
)


class EquipmentService:
    def __init__(self, repository, resources):
        self.repository = repository
        self.resources = resources

    async def create(self, resource_id, payload, user):
        if user.role != "admin":
            raise ForbiddenError("Недостаточно прав")

        resource = await self.resources.get_by_id(resource_id)

        if resource is None:
            raise NotFoundError("Переговорка не найдена")

        if not resource.is_active:
            raise ConflictError("RESOURCE_INACTIVE", "Переговорка неактивна")

        equipment = await self.repository.create(resource_id, payload.name)

        if equipment is None:
            raise ConflictError(
                "EQUIPMENT_ALREADY_EXISTS", "Такое оборудование уже добавлено"
            )

        await self.repository.session.commit()

        return equipment

    async def list_equipment(self, resource_id):
        resource = await self.resources.get_by_id(resource_id)

        if resource is None:
            raise NotFoundError("Переговорка не найдена")

        items = await self.repository.list_equipment(resource_id)

        return EquipmentList(
            data=[EquipmentResponse.model_validate(item) for item in items]
        )

    async def filter_resources(self, name, limit, offset):
        limit = min(limit, 100)

        resources, total = await self.repository.filter_resources(name, limit, offset)

        return ResourceList(
            data=[ResourceResponse.model_validate(resource) for resource in resources],
            pagination=Pagination(
                total=total, limit=limit, offset=offset, has_more=offset + limit < total
            ),
        )
