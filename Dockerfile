# Political Avatar: web app + Python API in one small, unprivileged image.
# Build and run with deploy/compose.yaml (see deploy/README.md).

# 1. Build the React app.
FROM node:26-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# 2. Python runtime. The engine only uses the standard library.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin avatar
WORKDIR /app
COPY *.py ./
COPY baselines/ baselines/
COPY locales/ locales/
COPY --from=web /web/dist/ web/dist/
USER avatar
EXPOSE 8765
# 0.0.0.0 inside the container only; compose.yaml publishes it on the
# desktop's 127.0.0.1, so only Tailscale (or the desktop itself) can reach it.
# Hosts such as Render pass the port to listen on in $PORT (8765 otherwise).
CMD ["sh", "-c", "exec python server.py --port ${PORT:-8765} --host 0.0.0.0 --no-browser"]
