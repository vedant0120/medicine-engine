# Task: Project Scaffolding (Directory Structure, .env.example, .gitignore)

## Description
Create the full project directory structure, a `.env.example` file documenting all required environment variables, and a comprehensive `.gitignore`. This establishes the repository layout that all other tasks build upon.

## Background
A well-defined project structure ensures consistency across the team and makes it clear where each component lives. The `.env.example` serves as documentation for required configuration without exposing secrets. The `.gitignore` prevents committing build artifacts, secrets, and IDE files. This task should be implemented first (or in parallel with Task 01) since other tasks create files within this structure.

## Technical Requirements
1. Create the directory tree as specified below
2. Create `.env.example` with all environment variables used by Docker Compose and the backend
3. Create `.gitignore` covering Python, Docker, Node, IDE, OS, and project-specific patterns
4. Create a root `README.md` with project overview and quickstart instructions
5. Create `backend/pytest.ini` (or `pyproject.toml` section) for pytest configuration
6. All directories that would otherwise be empty should contain a `.gitkeep` file

## Dependencies
- None (can be done in parallel with Task 01)

## Implementation Approach

### Directory structure to create

```
medicine-engine/
├── backend/
│   ├── app/
│   │   └── __init__.py
│   ├── tests/
│   │   └── __init__.py
│   ├── Dockerfile
│   └── requirements.txt
├── nginx/
│   ├── nginx.conf
│   └── conf.d/
│       └── default.conf
├── infra/
│   └── setup-vm.sh
├── planning/
│   └── implementation/
│       └── step01/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

### Create file: `medicine-engine/.env.example`

```bash
# PostgreSQL / TimescaleDB
POSTGRES_USER=medicine
POSTGRES_PASSWORD=changeme_postgres_password
POSTGRES_DB=medicine_db

# Redis
REDIS_PASSWORD=changeme_redis_password

# Typesense
TYPESENSE_API_KEY=changeme_typesense_api_key

# Backend (constructed from above, but can be overridden)
DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
TYPESENSE_HOST=typesense
TYPESENSE_PORT=8108
```

### Create file: `medicine-engine/.gitignore`

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.egg-info/
dist/
build/
*.egg
.venv/
venv/
env/

# pytest
.pytest_cache/
htmlcov/
.coverage
coverage.xml

# Environment
.env

# Docker
docker-compose.override.yml

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
*.log

# Data volumes (if local)
pgdata/
redisdata/
typesensedata/
```

### Create file: `medicine-engine/README.md`

```markdown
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
```

### Create file: `medicine-engine/backend/pyproject.toml`

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

### Create empty marker files

```bash
touch medicine-engine/backend/app/__init__.py
touch medicine-engine/backend/tests/__init__.py
touch medicine-engine/infra/.gitkeep
```

## Acceptance Criteria

### Scenario: Directory structure is complete
**Given** the project has been scaffolded
**When** listing the directory tree from the project root
**Then** all directories (`backend/app`, `backend/tests`, `nginx/conf.d`, `infra`) exist

### Scenario: .env.example documents all required variables
**Given** the `.env.example` file exists
**When** reading its contents
**Then** it contains entries for `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `REDIS_PASSWORD`, `TYPESENSE_API_KEY`, `DATABASE_URL`, `REDIS_URL`, `TYPESENSE_HOST`, and `TYPESENSE_PORT`

### Scenario: .gitignore prevents committing secrets and artifacts
**Given** the `.gitignore` file exists and a `.env` file is created
**When** running `git status`
**Then** `.env`, `__pycache__/`, `.pytest_cache/`, and `.venv/` are not listed as untracked files

### Scenario: README provides working quickstart
**Given** a new developer clones the repository
**When** following the Quickstart section in `README.md`
**Then** they can bring up the stack with `docker compose up -d` and verify with `curl http://localhost/health`

## Metadata
- **Complexity**: Low
- **Labels**: scaffolding, project-setup, documentation, step-01
- **Required Skills**: Project organization, Git, Docker Compose basics, Markdown
