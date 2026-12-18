import asyncio
import httpx
from contextlib import asynccontextmanager, suppress
from app.config import settings
from app.calendar_client import CalendarClient
from app.tasks import expire_bookings
from app.database import engine
from app.routers import bookings
from app.errors import ConflictError, BookingValidationError, InvalidRequestError
from uuid import uuid4
from app.routers import resources
from app.errors import ForbiddenError, NotFoundError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.routers import auth
from app.errors import UnauthorizedError
from app.routers import equipment


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(
        base_url=settings.calendar_base_url.rstrip("/") + "/",
        timeout=httpx.Timeout(2.0, connect=1.0),
    ) as client:

        app.state.calendar = CalendarClient(client)

        task = asyncio.create_task(expire_bookings())

        try:
            yield
        finally:
            task.cancel()

            with suppress(asyncio.CancelledError):
                await task

            await engine.dispose()


app = FastAPI(title="Meeting Room Booking API", lifespan=lifespan)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(resources.router, prefix="/api/v1")
app.include_router(bookings.router, prefix="/api/v1")
app.include_router(equipment.router, prefix="/api/v1")


@app.get("/api/v1/health", tags=["system"])
async def health():
    return {"status": "ok"}


@app.exception_handler(UnauthorizedError)
async def unauthorized_handler(request: Request, exc: UnauthorizedError):
    return JSONResponse(
        status_code=401,
        content={
            "error": {
                "code": "UNAUTHORIZED",
                "message": str(exc),
                "details": [],
                "request_id": str(uuid4()),
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    details = [
        {
            "field": str(error["loc"][-1]),
            "issue": error["type"],
            "message": error["msg"],
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Некорректные данные запроса",
                "details": details,
                "request_id": str(uuid4()),
            }
        },
    )


@app.exception_handler(ForbiddenError)
async def forbidden_handler(request: Request, exc: ForbiddenError):
    return JSONResponse(
        status_code=403,
        content={
            "error": {
                "code": "FORBIDDEN",
                "message": str(exc),
                "details": [],
                "request_id": str(uuid4()),
            }
        },
    )


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError):
    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": "NOT_FOUND",
                "message": str(exc),
                "details": [],
                "request_id": str(uuid4()),
            }
        },
    )


@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, exc: ConflictError):
    return JSONResponse(
        status_code=409,
        content={
            "error": {
                "code": exc.code,
                "message": str(exc),
                "details": [],
                "request_id": str(uuid4()),
            }
        },
    )


@app.exception_handler(BookingValidationError)
async def booking_validation_handler(request: Request, exc: BookingValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": exc.code,
                "message": str(exc),
                "details": [
                    {"field": exc.field, "issue": "business_rule", "message": str(exc)}
                ],
                "request_id": str(uuid4()),
            }
        },
    )


@app.exception_handler(InvalidRequestError)
async def invalid_request_handler(request: Request, exc: InvalidRequestError):
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "code": "INVALID_REQUEST",
                "message": str(exc),
                "details": [],
                "request_id": str(uuid4()),
            }
        },
    )
