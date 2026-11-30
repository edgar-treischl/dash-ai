FROM ghcr.io/astral-sh/uv:0.12.7 AS uv

FROM python:3.12-slim

COPY --from=uv /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_NO_SYNC=1 \
    UV_CACHE_DIR=/tmp/uv-cache

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY config ./config
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable \
    && mkdir -p /app/data \
    && useradd --create-home --uid 10001 dash-ai \
    && chown dash-ai:dash-ai /app/data

ENV PATH="/app/.venv/bin:${PATH}" \
    UV_CACHE_DIR=/home/dash-ai/.cache/uv

USER dash-ai

EXPOSE 8000

CMD ["uvicorn", "dash_ai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
