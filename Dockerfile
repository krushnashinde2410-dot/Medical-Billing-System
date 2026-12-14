
# Stage 1: Build React frontend
FROM node:20-alpine AS frontend-build

WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build


# Stage 2: Python FastAPI backend
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV HOST=0.0.0.0
ENV PORT=10000
ENV NO_BROWSER=1

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy backend and application files
COPY . .

# Copy compiled React frontend
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

# Create runtime directories
RUN mkdir -p /app/data /app/backups

EXPOSE 10000

CMD ["python", "app.py"]
