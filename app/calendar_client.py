import asyncio
import random
import httpx

from datetime import date


class CalendarClient:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self.cache = {}
        self.lock = asyncio.Lock()

    async def is_working_day(self, day: date):
        async with self.lock:
            if day in self.cache:
                return self.cache[day], False

            for attempt in range(3):
                try:
                    response = await self.client.get(
                        day.strftime("%Y%m%d")
                    )

                    response.raise_for_status()

                    value = response.text.strip()

                    if value in ("0", "1"):
                        working = value == "0"
                        self.cache[day] = working
                        return working, False

                    break

                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code < 500:
                        break

                except (
                    httpx.TimeoutException,
                    httpx.NetworkError,
                    httpx.RemoteProtocolError
                ):
                    pass

                if attempt < 2:
                    await asyncio.sleep(
                        0.3 * 2 ** attempt + random.uniform(0, 0.2)
                    )

            return day.weekday() < 5, True