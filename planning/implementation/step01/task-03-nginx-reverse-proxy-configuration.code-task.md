# Task: Nginx Reverse Proxy Configuration

## Description
Configure Nginx as a reverse proxy that routes HTTP traffic to the FastAPI backend, serves static files, and provides security headers. The configuration proxies `/api/` and `/health` to the backend service and is ready for future TLS termination.

## Background
Nginx sits in front of the FastAPI application to handle TLS termination (future), request buffering, static file serving, rate limiting, and security headers. In the Docker Compose stack, Nginx is the only service exposing ports 80/443 to the public internet. All API traffic is proxied to the `backend` container on the internal Docker network. This task creates the Nginx config files that are bind-mounted into the Nginx container.

## Technical Requirements
1. Create `nginx/nginx.conf` — main Nginx configuration with worker processes, logging, and gzip
2. Create `nginx/conf.d/default.conf` — server block with proxy rules
3. Proxy `/api/` requests to `http://backend:8000`
4. Proxy `/health` to `http://backend:8000/health`
5. Add security headers: `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Referrer-Policy`
6. Enable gzip compression for JSON and text responses
7. Set client max body size to 10 MB
8. Configure proxy headers: `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`, `Host`
9. Return 444 for requests without a valid Host header (bot protection)
10. Log access and errors to stdout/stderr for Docker log collection

## Dependencies
- Task 02: Docker Compose Stack Definition (Nginx service references these config files)

## Implementation Approach

### Create file: `medicine-engine/nginx/nginx.conf`

```nginx
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for"';

    access_log /var/log/nginx/access.log main;

    sendfile on;
    tcp_nopush on;
    keepalive_timeout 65;
    client_max_body_size 10m;

    gzip on;
    gzip_types application/json text/plain text/css application/javascript;
    gzip_min_length 256;

    include /etc/nginx/conf.d/*.conf;
}
```

### Create file: `medicine-engine/nginx/conf.d/default.conf`

```nginx
upstream backend {
    server backend:8000;
}

server {
    listen 80;
    server_name _;

    # Security headers
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Health check — no logging
    location = /health {
        access_log off;
        proxy_pass http://backend/health;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # API routes
    location /api/ {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 30s;
        proxy_connect_timeout 5s;
    }

    # Reject everything else
    location / {
        return 404;
    }
}

# Drop connections with no valid Host header
server {
    listen 80 default_server;
    server_name "";
    return 444;
}
```

### Verification

```bash
# Test Nginx config syntax inside the container
docker compose exec nginx nginx -t

# Test health endpoint through Nginx
curl -sf http://localhost/health

# Verify security headers
curl -sI http://localhost/health | grep -E "X-Content-Type|X-Frame|X-XSS|Referrer"

# Verify non-API paths return 404
curl -s -o /dev/null -w "%{http_code}" http://localhost/random-path
# Expected: 404
```

## Acceptance Criteria

### Scenario: Health endpoint is proxied correctly
**Given** the full Docker Compose stack is running
**When** sending `GET http://localhost/health`
**Then** the response is `200 OK` with JSON body `{"status": "ok"}`

### Scenario: Security headers are present
**Given** the Nginx container is running
**When** inspecting response headers from any proxied request
**Then** headers `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`, and `Referrer-Policy: strict-origin-when-cross-origin` are all present

### Scenario: Non-API paths return 404
**Given** the Nginx container is running
**When** sending `GET http://localhost/some-random-path`
**Then** the response status is `404`

### Scenario: Nginx config is syntactically valid
**Given** the Nginx config files are mounted
**When** running `nginx -t` inside the container
**Then** the output reports "syntax is ok" and "test is successful"

## Metadata
- **Complexity**: Low
- **Labels**: nginx, reverse-proxy, infrastructure, step-01
- **Required Skills**: Nginx configuration, reverse proxy patterns, HTTP security headers
