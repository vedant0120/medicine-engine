# Medicine Price Comparison Engine

Compare medicine prices across Indian online pharmacies using automated scraping, time-series storage, and fast search.

## Tech Stack

- **Backend**: FastAPI (Python 3.12)
- **Database**: PostgreSQL 16 + TimescaleDB
- **Search**: Typesense 27.1
- **Cache**: Redis 7
- **Proxy**: Nginx
- **Infrastructure**: Oracle Cloud ARM VM (Ubuntu 22.04 aarch64)

## Quickstart

1. Copy environment file and fill in secrets:
   ```bash
   cp .env.example .env
   # Edit .env with real passwords/keys
   ```

2. Start all services:
   ```bash
   docker compose up -d
   ```

3. Verify health:
   ```bash
   curl http://localhost/health
   ```

## Development

Run backend tests:
```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

## Project Structure

```
├── backend/          # FastAPI application
├── nginx/            # Nginx reverse proxy config
├── infra/            # Server provisioning scripts
├── planning/         # Implementation plans and task files
└── docker-compose.yml
```
