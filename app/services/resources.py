from app.repositories.resources import ResourceRepository
from app.errors import ForbiddenError, NotFoundError
from app.schemas import Pagination, ResourceList, ResourceResponse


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