from fastapi import APIRouter, Depends, Path, Query

from app.dependencies import get_current_user, get_equipment_service

from app.schemas import (
    CreateEquipmentRequest,
    EquipmentResponse,
    EquipmentList,
    EquipmentName,
    ResourceList,
)

router = APIRouter(tags=["equipment"])


@router.post(
    "/resources/{resource_id}/equipment",
    response_model=EquipmentResponse,
    status_code=201,
)
async def create_equipment(
    payload: CreateEquipmentRequest,
    resource_id: int = Path(ge=1),
    user=Depends(get_current_user),
    service=Depends(get_equipment_service),
):
    return await service.create(resource_id, payload, user)


@router.get("/resources/{resource_id}/equipment", response_model=EquipmentList)
async def list_equipment(
    resource_id: int = Path(ge=1),
    user=Depends(get_current_user),
    service=Depends(get_equipment_service),
):
    return await service.list_equipment(resource_id)


@router.get("/equipment/resources", response_model=ResourceList)
async def filter_resources(
    name: EquipmentName,
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0),
    user=Depends(get_current_user),
    service=Depends(get_equipment_service),
):
    return await service.filter_resources(name, limit, offset)
