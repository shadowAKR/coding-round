FROM node:20-alpine AS frontend
WORKDIR /build/frontend
COPY shared/ ../shared/
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY shared/ shared/
COPY backend/ backend/
COPY --from=frontend /build/frontend/dist frontend/dist
RUN useradd --system team
USER team
WORKDIR /app/backend
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && python -m scripts.add_team --default && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4 --no-access-log"]
