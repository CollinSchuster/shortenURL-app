# Build stage: has the tools to install dependencies. None of it ships.
FROM python:3.13-slim-trixie@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS build
COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# Dependencies first, so changing app code does not reinstall them.
COPY pyproject.toml uv.lock .python-version README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

# Final stage: Python and nothing else. No shell or package manager, and not root.
FROM gcr.io/distroless/python3-debian13:nonroot@sha256:ea9e345788506e3b546f48ac256f461ab4c98bd08360878ae27fb1ec500304f0
COPY --from=build /app/.venv/lib/python3.13/site-packages /app/site-packages
ENV PYTHONPATH=/app/site-packages PYTHONUNBUFFERED=1
# Numeric, so Kubernetes can confirm the user is not root.
USER 65532:65532
EXPOSE 8000
ENTRYPOINT ["python3", "-m", "uvicorn", "--factory", "shortener.main:app_from_env", "--host", "0.0.0.0", "--port", "8000"]
