# syntax=docker/dockerfile:1.7
# The Next.js storefront. Build from the repo root:
#   docker build -f docker/web.Dockerfile --build-arg VERSION=dev -t elegance/web:dev .
# Pin the base image by digest before Phase 3 (Renovate keeps it fresh).
ARG NODE_IMAGE=node:22-alpine

FROM ${NODE_IMAGE} AS deps
WORKDIR /app
COPY services/web/package.json services/web/package-lock.json ./
RUN npm ci --no-audit --no-fund

FROM ${NODE_IMAGE} AS build
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY services/web/ ./
RUN npm run build

FROM ${NODE_IMAGE} AS runtime
ARG VERSION=dev
LABEL org.opencontainers.image.source="https://github.com/Mbitajeff/aws-elegance-aiops-platform" \
      org.opencontainers.image.title="elegance-web"
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=8080 \
    APP_VERSION=${VERSION}
# Apply Alpine security fixes released after the base image was built (keeps Trivy green).
# npm is not needed at runtime, so it is removed to shrink the attack surface.
RUN apk upgrade --no-cache \
 && rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx \
 && adduser -D -H -u 10001 -s /sbin/nologin elegance
WORKDIR /srv
# Standalone output: server.js plus only the node_modules it actually imports.
COPY --from=build --chown=10001:10001 /app/.next/standalone ./
COPY --from=build --chown=10001:10001 /app/.next/static ./.next/static
COPY --from=build --chown=10001:10001 /app/public ./public
USER 10001
EXPOSE 8080
CMD ["node", "server.js"]
