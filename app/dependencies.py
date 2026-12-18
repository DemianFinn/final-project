from fastapi import Request
import jwt
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.security import decode_token
from app.repositories.users import UserRepository
from app.errors import UnauthorizedError


bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: AsyncSession = Depends(get_session)
):
    if credentials is None:
        raise UnauthorizedError("Токен отсутствует")

    try:
        user_id = decode_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError):
        raise UnauthorizedError("Недействительный токен")

    user = await UserRepository(session).get_by_id(user_id)

    if user is None:
        raise UnauthorizedError("Пользователь не найден")

    return user

from app.repositories.resources import ResourceRepository
from app.services.resources import ResourceService


def get_resource_service(
    session: AsyncSession = Depends(get_session)
):
    return ResourceService(ResourceRepository(session))

from app.repositories.bookings import BookingRepository
from app.services.bookings import BookingService


def get_booking_service(
    request: Request,
    session: AsyncSession = Depends(get_session)
):
    return BookingService(
        BookingRepository(session),
        ResourceRepository(session),
        request.app.state.calendar
    )

from app.repositories.equipment import EquipmentRepository
from app.services.equipment import EquipmentService


def get_equipment_service(
    session: AsyncSession = Depends(get_session)
):
    return EquipmentService(
        EquipmentRepository(session),
        ResourceRepository(session)
    )