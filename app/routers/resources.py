from fastapi import APIRouter, Depends, Query, Path, Response
from datetime import date
from app.schemas import AvailabilityResponse
from app.dependencies import get_current_user, get_resource_service
from app.services.resources import ResourceService
from app.schemas import (
    CreateResourceRequest,
    ResourceResponse,
    ResourceList
)


router = APIRouter(prefix="/resources", tags=["resources"])


@router.post("", response_model=ResourceResponse, status_code=201)
async def create_resource(
    payload: CreateResourceRequest,
    response: Response,
    user=Depends(get_current_user),
    service: ResourceService = Depends(get_resource_service)
):
    resource = await service.create(payload, user)

    response.headers["Location"] = f"/api/v1/resources/{resource.id}"

    return resource


@router.get("", response_model=ResourceList)
async def list_resources(
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0),
    is_active: bool | None = None,
    user=Depends(get_current_user),
    service: ResourceService = Depends(get_resource_service)
):
    return await service.list_resources(limit, offset, is_active)


@router.get("/{resource_id}", response_model=ResourceResponse)
async def get_resource(
    resource_id: int = Path(ge=1),
    user=Depends(get_current_user),
    service: ResourceService = Depends(get_resource_service)
):
    return await service.get(resource_id)

@router.get(
    "/{resource_id}/availability",
    response_model=AvailabilityResponse
)
async def get_availability(
    resource_id: int = Path(ge=1),
    day: date = Query(..., alias="date"),
    user=Depends(get_current_user),
    service: ResourceService = Depends(get_resource_service)
):
    return await service.availability(resource_id, day)