# Single image for all process types (api / worker / scheduler / telegram).
# The process is chosen at runtime by docker/entrypoint.sh via the first argument.
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies first (better layer caching). Runtime deps only by default;
# pass --build-arg INSTALL_DEV=1 to include dev tooling for CI/local images.
COPY pyproject.toml README.md ./
COPY src ./src

ARG INSTALL_DEV=0
RUN pip install --upgrade pip \
 && if [ "$INSTALL_DEV" = "1" ]; then pip install ".[dev]"; else pip install "."; fi

COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# Drop privileges.
RUN useradd --create-home --uid 10001 appuser
USER appuser

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["api"]
