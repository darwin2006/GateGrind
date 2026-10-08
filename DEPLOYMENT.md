# Deployment Guide — VLSI Practice Platform

This document provides complete instructions for deploying the **VLSI Practice Platform** to a production Linux VPS environment (e.g., Ubuntu 22.04 / 24.04 LTS) with Supabase PostgreSQL, FastAPI single-server frontend/backend, and Docker-sandboxed Verilog execution.

---

## 1. Architecture Overview

```text
Internet (Port 443)
       │
  [HTTPS / TLS]
       │
┌──────▼─────────────────────────────────────────────────────────────┐
│ Linux VPS (Ubuntu)                                                │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │ Nginx Reverse Proxy (SSL Termination / Port 443 -> 8000)    │  │
│  └──────────────────────────────┬──────────────────────────────┘  │
│                                 │                                 │
│  ┌──────────────────────────────▼──────────────────────────────┐  │
│  │ FastAPI Container (vlsi-practice-app)                       │  │
│  │  - Serves Google Stitch HTML/CSS/JS frontend                │  │
│  │  - Serves REST API endpoints (/api/...)                      │  │
│  │  - Interacts with Host Docker Daemon (/var/run/docker.sock)  │  │
│  └──────────────┬──────────────────────────────┬───────────────┘  │
│                 │                              │                  │
└─────────────────┼──────────────────────────────┼──────────────────┘
                  │                              │
                  ▼                              ▼
     ┌────────────────────────┐     ┌────────────────────────┐
     │ Supabase PostgreSQL    │     │ Docker Sandbox Engine  │
     │ - Problem Metadata     │     │ - `--network none`     │
     │ - Submissions History  │     │ - Memory & CPU Caps    │
     │                        │     │ - Read-Only Filesystem │
     └────────────────────────┘     └────────────────────────┘
```

---

## 2. Environment Variables Configuration

The application reads configuration from environment variables (or a `.env` file).

| Variable Name | Description | Example / Default |
|---|---|---|
| `DATABASE_URL` | Supabase PostgreSQL connection URI | `postgresql://postgres:[PASSWORD]@db.[HOST].supabase.co:5432/postgres` |
| `FRONTEND_ORIGINS` | Allowed CORS origins (comma-separated) | `http://localhost:5173,http://127.0.0.1:8000,https://yourdomain.com` |
| `PORT` | HTTP server listening port | `8000` |

> **IMPORTANT SECURITY RULES**:
> - Never commit `.env` or credentials to Git.
> - Store database passwords securely in production environment variables.

---

## 3. Local Development Setup

To run locally without Docker:

1. **Install Dependencies**:
   ```bash
   python -m pip install -r requirements.txt
   ```

2. **Initialize Database**:
   ```bash
   python -m backend.database
   ```

3. **Start Development Server**:
   ```bash
   python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
   ```

---

## 4. Production VPS Deployment (Ubuntu Linux)

### Step 1: Provision & Secure VPS
- Provision an Ubuntu 22.04 LTS or 24.04 LTS server (minimum 2 GB RAM recommended).
- Configure SSH key authentication and disable password login.
- Configure Firewall (`ufw`):
  ```bash
  sudo ufw allow 22/tcp
  sudo ufw allow 80/tcp
  sudo ufw allow 443/tcp
  sudo ufw enable
  ```

### Step 2: Install Docker Engine
Install official Docker Engine on Ubuntu:
```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.tokyo/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch="$(dpkg --print-architecture)" signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  "$(. /etc/os-release && echo "$VERSION_CODENAME")" stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

### Step 3: Clone Repository & Create `.env`
```bash
git clone https://github.com/your-org/Leet_verilog.git /opt/vlsi-platform
cd /opt/vlsi-platform

cat << 'EOF' > .env
DATABASE_URL=postgresql://postgres:YOUR_REAL_SUPABASE_PASSWORD@db.YOUR_SUPABASE_ID.supabase.co:5432/postgres
FRONTEND_ORIGINS=https://yourdomain.com,http://127.0.0.1:8000
PORT=8000
EOF
```

### Step 4: Build Docker Images
Build the grading sandbox image and the production web app image:

```bash
# 1. Build sandboxed grading container image
docker build -t vlsi-sandbox:latest -f sandbox/Dockerfile sandbox

# 2. Build production web application container image
docker build -t vlsi-practice-app:latest .
```

### Step 5: Start Application Container
Launch the application container with access to `/var/run/docker.sock` so it can trigger isolated container runs:

```bash
docker run -d \
  --name vlsi-practice-web \
  --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  --env-file .env \
  -v /var/run/docker.sock:/var/run/docker.sock \
  vlsi-practice-app:latest
```

Alternatively, use `docker-compose`:
```bash
docker compose up -d
```

### Step 6: Configure Nginx & HTTPS (Let's Encrypt)
Install Nginx and Certbot:
```bash
sudo apt-get install -y nginx certbot python3-certbot-nginx
```

Create `/etc/nginx/sites-available/vlsi-platform`:
```nginx
server {
    server_name yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable site and acquire SSL certificate:
```bash
sudo ln -s /etc/nginx/sites-available/vlsi-platform /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

sudo certbot --nginx -d yourdomain.com
```

---

## 5. Verification & Health Monitoring

1. **Verify Health Check Endpoint**:
   ```bash
   curl -i https://yourdomain.com/api/health
   # Expected response: {"status":"healthy"}
   ```

2. **Verify Database Auto-Sync**:
   ```bash
   curl -i https://yourdomain.com/api/problems
   # Expected response: JSON list of problems (mux2to1, configurable_alu, priority_arbiter)
   ```

3. **Verify Verilog Grading**:
   Submit code via browser at `https://yourdomain.com/problem.html?id=mux2to1` or via `curl`:
   ```bash
   curl -X POST https://yourdomain.com/api/problems/mux2to1/submit \
     -H "Content-Type: application/json" \
     -d '{"code": "module mux2to1(input wire a, b, sel, output wire y); assign y = sel ? b : a; endmodule"}'
   ```

---

## 6. Security Bounds Summary

- **Sandboxed Container Specs**:
  - `--network none` (Zero inbound/outbound networking)
  - `--memory 256m --memory-swap 256m` (Memory restriction)
  - `--cpus 0.5` (CPU restriction)
  - `--pids-limit 64` (Fork-bomb prevention)
  - `--cap-drop ALL --security-opt no-new-privileges` (Dropped Linux capabilities)
  - `--read-only` root filesystem
  - Temporary in-memory `/tmp` and `/work` `tmpfs` mounts
  - Non-root user `sandboxuser` (UID 1000)
- **Docker Socket Security**: Never expose Docker TCP socket (port 2375/2376) to the public internet. Keep Docker socket local to `/var/run/docker.sock`.
