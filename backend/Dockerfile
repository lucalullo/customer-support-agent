FROM python:3.12-slim-bookworm AS dependencies
WORKDIR /app
RUN pip install --no-cache-dir --index-url https://pypi.org/simple uv==0.14.0
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1
COPY migrations migrations
COPY src src

FROM dependencies AS integration
RUN uv sync --locked --extra ai --no-cache
USER 10001:10001

FROM integration AS test
USER 0:0
COPY tests tests

FROM python:3.12-slim-bookworm AS runtime
WORKDIR /app
COPY --from=dependencies /app /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["uvicorn", "support.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--no-proxy-headers"]
