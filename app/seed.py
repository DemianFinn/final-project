import asyncio

from sqlalchemy import select
from app.database import SessionLocal, engine
from app.models import User
from app.security import hash_password


async def seed():
    users = [
        ("alice", "alice-secret", "employee"),
        ("bob", "bob-secret", "employee"),
        ("admin", "admin-secret", "admin")
    ]

    async with SessionLocal() as session:
        async with session.begin():
            for username, password, role in users:
                result = await session.execute(
                    select(User).where(User.username == username)
                )

                if result.scalar_one_or_none() is None:
                    session.add(User(
                        username=username,
                        password_hash=hash_password(password),
                        role=role
                    ))

    await engine.dispose()
    print("Users created")


if __name__ == "__main__":
    asyncio.run(seed())