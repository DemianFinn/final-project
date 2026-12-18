import asyncio
from app.repositories.users import UserRepository
from app.security import verify_password, create_token
from app.errors import UnauthorizedError


class AuthService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    async def login(self, username: str, password: str):
        user = await self.repository.get_by_username(username)

        if user is None:
            raise UnauthorizedError("Неверный логин или пароль")

        valid = await asyncio.to_thread(verify_password, password, user.password_hash)

        if not valid:
            raise UnauthorizedError("Неверный логин или пароль")

        return create_token(user.id)
