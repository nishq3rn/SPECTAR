# PROJECT SPECTAR — PHASE 14 SPECIFICATION DOCUMENT
## Document Identifier: `SPEC-DOC-221`
## Title: Containerization, Deployment Guide & Operational Profiles
## Classification: SENSITIVE AEROSPACE EMBEDDED SYSTEM PROTOTYPE — SIH26054
## Version: 1.0.0
## Date: 2026-11-18
## Author: Senior DevOps Architect & Systems Integration Lead, PROJECT SPECTAR

---

### Executive Summary

This document specifies the deployment architecture, containerization configuration, resource constraints, and operational runbooks for PROJECT SPECTAR. Three verified deployment topologies are detailed: Native Single-Port Production, Dual-Process Development, and Multi-Stage Containerized Deployment via Docker Compose.

---

### 1. Deployment Mode Matrix

| Mode | Target Context | Port(s) | Dependencies | Command |
| :--- | :--- | :--- | :--- | :--- |
| **1. Local Production Demo** | Ground Control Station Laptop | `8000` | Python 3.10+ | `python3 scripts/start_spectar.py` |
| **2. Dual-Process Dev** | Software Development Workstation | `8000` (API), `5173` (Vite) | Python 3.10+, Node.js 20+ | `./scripts/start_spectar.sh --dev` |
| **3. Containerized Demo** | Air-Gapped Mission Server / Docker | `8000` (Unified) | Docker Engine, Compose v2 | `docker compose up --build` |

---

### 2. Multi-Stage Container Architecture (`Dockerfile`)

The container definition adopts an optimized multi-stage build pattern:
- **Build Stage 1 (`frontend-builder`):** Utilizes `node:20-alpine` to compile TypeScript React components into minimized static HTML/JS/CSS assets (`frontend/dist/`), ensuring build-time dependencies (`typescript`, `vite`, `tailwindcss`) are not included in the runtime image.
- **Runtime Stage 2 (`runtime`):** Utilizes `python:3.12-slim`, installs backend dependencies, copies physics models, 10 machine learning model artifacts, configuration YAMLs, and embeds the compiled frontend into `frontend/dist`.
- **Image Size:** Under 380 MB total compressed image footprint.
- **Resource Constraints:** Designed to operate on 0.5 – 2.0 vCPU and 256 MB – 1024 MB RAM.

---

### 3. Containerized Orchestration (`docker-compose.yml`)

The platform is orchestrated with persistent storage volumes ensuring zero operational state loss across container rebuilds:

```yaml
version: '3.8'

services:
  spectar-gateway:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: spectar-propulsion-gateway
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      - SPECTAR_ENV=production
      - SPECTAR_DEBUG=false
      - SPECTAR_API_HOST=0.0.0.0
      - SPECTAR_API_PORT=8000
    volumes:
      - spectar-data:/app/data
      - spectar-logs:/app/logs
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 15s
      timeout: 5s
      retries: 3
```

#### Step-by-Step Container Deployment:
1. Ensure Docker is running: `docker info`
2. Build and launch:
   ```bash
   docker compose up --build -d
   ```
3. Inspect operational container logs:
   ```bash
   docker compose logs -f spectar-gateway
   ```
4. Verify health probe status:
   ```bash
   docker compose ps
   ```
5. Access the GCS Web Interface in any modern browser:
   ```
   http://localhost:8000/
   ```
6. Graceful shutdown:
   ```bash
   docker compose down
   ```

---

### 4. Hardware Sizing & Mission-Computer Constraints

| Resource | Minimum (Field Demo) | Recommended (GCS Workstation) | Edge Embedded Baseline |
| :--- | :--- | :--- | :--- |
| **CPU Architecture** | x86_64 or arm64 (Apple Silicon) | 8-Core x86_64 or Apple Silicon M-series | Quad-core ARM Cortex-A72 |
| **System Memory** | 4.0 GB RAM | 16.0 GB RAM | 2.0 GB RAM |
| **Disk Storage** | 2.0 GB free SSD space | 10.0 GB free NVMe space | 1.0 GB eMMC / NVMe |
| **Network** | Loopback / Local Ethernet | Gigabit Ethernet | Isolated CAN-to-Ethernet Bus |
| **Operating System** | macOS 13+, Ubuntu 22.04 LTS | macOS 14+, Debian 12 | Yocto Linux / Ubuntu Core |
