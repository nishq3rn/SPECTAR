# ==============================================================================
# PROJECT SPECTAR - Multi-Stage Production Dockerfile
# System: AI-Enabled Real-Time Digital Twin System for Health Monitoring,
#         Fault Prediction and Mission Reliability of Aero-Piston Engines in MALE UAVs
# Target Powerplant: Austro Engine E4P / AE330 (EASA TCDS E.200 Issue 12)
# ==============================================================================

# ------------------------------------------------------------------------------
# STAGE 1: Frontend Build Stage
# ------------------------------------------------------------------------------
FROM node:20-alpine AS frontend-builder
WORKDIR /build

# Install dependencies first for optimal Docker layer caching
COPY frontend/package.json ./
RUN npm install

# Copy frontend source and compile production bundle
COPY frontend/ ./
RUN npm run build

# ------------------------------------------------------------------------------
# STAGE 2: Production Python Runtime Stage
# ------------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

# Set operational environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SPECTAR_ENV=production \
    SPECTAR_DEBUG=false \
    SPECTAR_API_HOST=0.0.0.0 \
    SPECTAR_API_PORT=8000

WORKDIR /app

# Install minimal OS dependencies for healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python backend dependencies
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

# Copy backend source, physics engines, ML models, and configurations
COPY backend/ ./backend/
COPY physics/ ./physics/
COPY digital_twin/ ./digital_twin/
COPY telemetry/ ./telemetry/
COPY diagnostics/ ./diagnostics/
COPY mission_reliability/ ./mission_reliability/
COPY voice_assistant/ ./voice_assistant/
COPY ml/ ./ml/
COPY configs/ ./configs/
COPY artifacts/ ./artifacts/
COPY data/ ./data/
COPY scripts/ ./scripts/
COPY .env.example ./.env

# Copy compiled frontend from Stage 1 into frontend/dist
COPY --from=frontend-builder /build/dist ./frontend/dist

# Ensure executable permissions on operational scripts
RUN chmod +x ./scripts/*.py ./scripts/*.sh

# Create persistent storage directories
RUN mkdir -p ./data/backups ./logs

# Expose unified Ground Control Station and API port
EXPOSE 8000

# Container healthcheck probe
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Launch SPECTAR unified gateway
ENTRYPOINT ["python3", "scripts/start_spectar.py"]
