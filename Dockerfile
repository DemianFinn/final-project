FROM python:3.12-slim-bookworm AS builder

WORKDIR /build

COPY requirements.txt requirements-starter.txt ./

RUN python -m venv /opt/venv
RUN /opt/venv/bin/pip install --no-cache-dir -r requirements.txt


FROM python:3.12-slim-bookworm

WORKDIR /app

ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

COPY --from=builder /opt/venv /opt/venv

RUN useradd --create-home appuser

COPY app ./app
COPY migrations ./migrations
COPY stub_calendar ./stub_calendar
COPY alembic.ini ./

USER appuser

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]