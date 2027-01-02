# syntax=docker/dockerfile:1.7
ARG PLAYWRIGHT_IMAGE=mcr.microsoft.com/playwright/python:v1.66.1-noble
FROM ${PLAYWRIGHT_IMAGE}

# Install uv from Astral's official minimal image
COPY --from=ghcr.io/astral-sh/uv:0.6 /uv /uvx /usr/local/bin/

ARG PROJECT_DIR
RUN test -n "${PROJECT_DIR}" || (echo "ERROR: PROJECT_DIR build arg is required (e.g., 01-feature-based)" && exit 1)

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_PREFERENCE=system \
    PYTHONUNBUFFERED=1

WORKDIR /workspace/${PROJECT_DIR}

# Copy dependency manifest first for optimal layer caching
COPY ${PROJECT_DIR}/pyproject.toml ${PROJECT_DIR}/uv.lock ${PROJECT_DIR}/.python-version ./
RUN uv sync --frozen --no-install-project

# Copy only the target subproject to enforce strict Monorepo isolation
COPY ${PROJECT_DIR}/ ./

# Allow passing any pytest flags directly via `docker compose run --rm <service> <args>`
ENTRYPOINT ["uv", "run", "--no-sync", "pytest"]
