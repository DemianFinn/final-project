import asyncio
import logging

from datetime import datetime, timedelta, timezone
from sqlalchemy import update

from app.database import SessionLocal
from app.models import Booking


logger = logging.getLogger(__name__)


async def expire_bookings():
    while True:
        try:
            cutoff = datetime.now(timezone.utc) - timedelta(minutes=15)

            async with SessionLocal.begin() as session:
                await session.execute(
                    update(Booking)
                    .where(
                        Booking.status == "pending",
                        Booking.created_at <= cutoff
                    )
                    .values(status="cancelled")
                )

        except Exception:
            logger.exception("Booking expiration failed")

        await asyncio.sleep(15)