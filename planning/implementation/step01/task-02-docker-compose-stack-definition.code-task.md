# Task: Docker Compose Stack Definition

## Description
Define the Docker Compose stack with PostgreSQL/TimescaleDB, Typesense, Redis, Nginx, and FastAPI services. All images must be arm64-compatible. Services should have health checks, proper networking, volume persistence, and environment variable configuration.

## Background
The Medicine Price Comparison Engine requires a multi-service architecture: TimescaleDB for time-series drug pricing data, Typesense for fast search, Redis for caching/rate-limiting, Nginx as a reverse proxy, and FastAPI as the application server. Docker Compose orchestrates these services on the single ARM VM. This task defines the complete stack; individual service configurations (Nginx config, FastAPI app) are handled in subsequent tasks.

## Technical Requirements
1. Use Docker Compose v3.8+ format
2. All images must be arm64-compatible variants
3. PostgreSQL/TimescaleDB: `timescale/timescaledb:latest-pg16` with persistent volume
4. Typesense: `typesense/typesense:27.1` with persistent volume and API key configuration
5. Redis: `redis:7-alpine` with persistent volume and optional password
6. Nginx: `nginx:alpine` with bind-mounted config, ports 80 and 443 exposed to host
7. FastAPI: custom build from `./backend/Dockerfile`, no ports exposed to host (proxied via Nginx)
8. All services on a shared `app-network` bridge network
9. Health checks for every service with appropriate intervals and retries
10. Environment variables sourced from `.env` file
11. Restart policy: `unless-stopped` for all services
12. FastAPI depends on db, redis, typesense being healthy

## Dependencies
- Task 01: Oracle Cloud ARM VM Provisioning (VM must exist to deploy onto)

## Implementation Approach

### Create file: `medicine-engine/docker-compose.yml`

```yaml
version: "3.8"

services:
  db:
    image: timescale/timescaledb:latest-pg16
    container_name: medicine-db
    restart: unless-stopped
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "127.0.0.1:5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - app-network

  redis:
    image: redis:7-alpine
    container_name: medicine-redis
    restart: unless-stopped
    command: redis-server --requirepass ${REDIS_PASSWORD}
    volumes:
      - redisdata:/data
    ports:
      - "127.0.0.1:6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "-a", "${REDIS_PASSWORD}", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - app-network

  typesense:
    image: typesense/typesense:27.1
    container_name: medicine-typesense
    restart: unless-stopped
    environment:
      TYPESENSE_API_KEY: ${TYPESENSE_API_KEY}
      TYPESENSE_DATA_DIR: /data
    volumes:
      - typesensedata:/data
    ports:
      - "127.0.0.1:8108:8108"
    healthcheck:
      test: ["CMD", "curl", "-sf", "http://localhost:8108/health"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - app-network

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: medicine-backend
    restart: unless-stopped
    environment:
      DATABASE_URL: postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
      REDIS_URL: redis://:${REDIS_PASSWORD}@redis:6379/0
      TYPESENSE_HOST: typesense
      TYPESENSE_PORT: 8108
      TYPESENSE_API_KEY: ${TYPESENSE_API_KEY}
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
      typesense:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-sf", "http://localhost:8000/health"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - app-network

  nginx:
    image: nginx:alpine
    container_name: medicine-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
    depends_on:
      backend:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-sf", "http://localhost:80/health"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - app-network

volumes:
  pgdata:
  redisdata:
  typesensedata:

networks:
  app-network:
    driver: bridge
```

### Verification commands (run on VM after deployment)

```bash
# Bring up the stack
docker compose up -d

# Check all services are healthy
docker compose ps

# Verify individual health checks
docker compose exec db pg_isready -U medicine -d medicine_db
docker compose exec redis redis-cli -a <password> ping
curl -s http://localhost:8108/health
curl -s http://localhost/health
```

## Acceptance Criteria

### Scenario: All services start successfully
**Given** the `.env` file is populated and Docker is installed
**When** running `docker compose up -d` from the project root
**Then** all 5 services (db, redis, typesense, backend, nginx) reach "healthy" status within 60 seconds

### Scenario: Data persists across restarts
**Given** all services are running
**When** running `docker compose down` followed by `docker compose up -d`
**Then** named volumes `pgdata`, `redisdata`, and `typesensedata` retain their data

### Scenario: Services communicate on internal network
**Given** all services are running
**When** the backend container attempts to connect to `db:5432`, `redis:6379`, and `typesense:8108`
**Then** all connections succeed using the `app-network` bridge network

### Scenario: Only intended ports are exposed to host
**Given** all services are running
**When** checking host-level port bindings
**Then** only ports 80 and 443 are bound to `0.0.0.0`; ports 5432, 6379, and 8108 are bound to `127.0.0.1` only

## Metadata
- **Complexity**: Medium
- **Labels**: docker, infrastructure, compose, step-01
- **Required Skills**: Docker Compose, container networking, health checks, arm64 images
