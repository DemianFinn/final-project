from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.repositories.users import UserRepository
from app.services.auth import AuthService
from app.schemas import TokenRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(session: AsyncSession = Depends(get_session)):
    return AuthService(UserRepository(session))


@router.post("/token", response_model=TokenResponse)
async def login(
    payload: TokenRequest, service: AuthService = Depends(get_auth_service)
):
    token = await service.login(payload.username, payload.password)
    return TokenResponse(access_token=token)
