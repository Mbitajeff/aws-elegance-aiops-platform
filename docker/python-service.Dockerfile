# syntax=docker/dockerfile:1.7
# One Dockerfile for every Python service. Build from the repo root:
#   docker build -f docker/python-service.Dockerfile --build-arg SERVICE=catalog -t elegance/catalog:dev .
# Pin the base image by digest before Phase 3 (Renovate keeps it fresh).
ARG PYTHON_IMAGE=python:3.12-slim

FROM ${PYTHON_IMAGE} AS build
ARG SERVICE
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
COPY libs/elegance_common ./libs/elegance_common
COPY services/${SERVICE}/requirements.txt ./requirements.txt
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install ./libs/elegance_common -r requirements.txt

FROM ${PYTHON_IMAGE} AS runtime
ARG SERVICE
ARG VERSION=dev
LABEL org.opencontainers.image.source="https://github.com/Mbitajeff/aws-elegance-aiops-platform" \
      org.opencontainers.image.title="elegance-${SERVICE}"
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_VERSION=${VERSION}
# Apply Debian security fixes released after the base image was built.
# Without this, Trivy fails the build on fixed HIGH CVEs (glibc, OpenSSL, zstd).
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin elegance
COPY --from=build /opt/venv /opt/venv
WORKDIR /srv
# app/ and, where present, migrations/ (tests are excluded by .dockerignore)
COPY services/${SERVICE}/ ./
USER 10001
EXPOSE 8080
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log", "--proxy-headers"]
