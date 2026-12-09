# EduTest — бір сервис: FastAPI backend + құрастырылған React frontend (Render үшін)

# ---- 1. Frontend құрастыру
FROM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# Frontend API-ге сол доменнен жүгінеді
ENV VITE_API_URL=/api
RUN npm run build

# ---- 2. Backend
FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FRONTEND_DIST_DIR=/app/frontend_dist \
    UPLOAD_DIR=/app/app/uploads
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt
COPY backend/ ./
COPY --from=frontend /frontend/dist /app/frontend_dist
RUN mkdir -p /app/app/uploads/avatars && chmod +x scripts/start.sh \
    && useradd --create-home --uid 10001 edutest && chown -R edutest /app/app/uploads
USER edutest
EXPOSE 8000
CMD ["sh", "scripts/start.sh"]
