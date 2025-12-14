# Installation Troubleshooting Guide

This guide helps resolve common installation issues, particularly on Windows.

## Common Issue: psycopg2-binary Installation Error

### Problem

When running `pip install -r requirements.txt`, you see an error like:

```
error: subprocess-exited-with-error
× python setup.py egg_info did not run successfully.
│ exit code: 1
```

This typically happens with `psycopg2-binary` on Windows.

### Solutions

#### Solution 1: Use Pre-built Wheel (Recommended for Windows)

```bash
# Install psycopg2-binary from pre-built wheel
pip install psycopg2-binary --only-binary :all:

# Then install remaining requirements
pip install -r requirements.txt
```

#### Solution 2: Use Docker Only (No Local Python Install)

Since all services run in Docker, you don't need to install Python dependencies locally for basic testing.

**Skip Python installation and use Docker:**

```bash
# Just start the system with Docker
docker-compose up -d

# All processing happens in containers
# No local Python dependencies needed!
```

#### Solution 3: Install Visual C++ Build Tools (Windows)

If you need local Python development:

1. Download Visual Studio Build Tools:
   https://visualstudio.microsoft.com/downloads/

2. Install "Desktop development with C++"

3. Retry installation:
   ```bash
   pip install -r requirements.txt
   ```

#### Solution 4: Use Conda (If using Anaconda/Miniconda)

```bash
# Install psycopg2 via conda
conda install -c conda-forge psycopg2

# Then install remaining requirements
pip install -r requirements.txt
```

#### Solution 5: Use Alternative Package

Create a new requirements file without psycopg2-binary:

```bash
# Create requirements-docker.txt (for Docker-only usage)
# This file excludes packages only needed for local development
```

## Quick Start Without Local Python

If you just want to test the system, you don't need Python installed locally:

### Windows

```bash
# 1. Ensure Docker Desktop is running

# 2. Start the system
start_and_test.bat

# 3. Test the flow
test_flow.bat
```

### Linux/macOS

```bash
# 1. Ensure Docker is running

# 2. Start the system
./start_and_test.sh

# 3. Test the flow
./test_flow.sh
```

## Testing Without Python Installation

You can test the entire system using only Docker and curl:

### 1. Start Services

```bash
docker-compose up -d
```

### 2. Initialize Databases

```bash
docker-compose run --rm api alembic upgrade head
docker-compose run --rm api python scripts/init_neo4j.py
docker-compose run --rm api python scripts/init_databases.py
```

### 3. Test with curl

```bash
# Health check
curl http://localhost:8000/health

# Create property
curl -X POST http://localhost:8000/api/properties \
  -H "Content-Type: application/json" \
  -d "{\"property_id\":\"TEST-001\",\"address\":\"123 Main St\"}"

# Upload document
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@test_data/sample.pdf" \
  -F "property_id=TEST-001"
```

### 4. Use Swagger UI

Open http://localhost:8000/docs in your browser for interactive testing.

## Alternative: Use requirements-docker.txt

I'll create a simplified requirements file for Docker-only usage:

```bash
# Use the Docker-specific requirements
pip install -r requirements-docker.txt
```

## When Do You Need Local Python?

You only need local Python installation if you want to:

1. **Run the API locally** (outside Docker)
2. **Develop new features** (code editing)
3. **Run unit tests locally** (pytest)

For **testing the system**, Docker is sufficient!

## Recommended Approach for Testing

### For End Users (Just Testing)

✅ **Use Docker only** - No Python installation needed
- Run `start_and_test.bat` (Windows) or `./start_and_test.sh` (Linux/macOS)
- Use Swagger UI at http://localhost:8000/docs
- Use curl for API testing

### For Developers (Code Development)

✅ **Install Python dependencies** - For local development
- Fix psycopg2-binary installation using solutions above
- Run tests locally with pytest
- Develop and debug code

## Verification

### Check Docker is Working

```bash
# Check Docker version
docker --version
docker-compose --version

# Check Docker is running
docker ps

# Should show no errors
```

### Check Services are Running

```bash
# Start services
docker-compose up -d

# Check status
docker-compose ps

# All services should show "Up"
```

### Test API

```bash
# Test health endpoint
curl http://localhost:8000/health

# Should return:
# {"status":"healthy","app":"Title Chain Automation System",...}
```

## Still Having Issues?

### Check Docker Desktop

**Windows:**
1. Open Docker Desktop
2. Ensure it's running (green icon in system tray)
3. Check Settings → Resources → ensure enough memory (8GB+)

**Linux:**
```bash
# Check Docker service
sudo systemctl status docker

# Start if not running
sudo systemctl start docker
```

### Check Ports

Ensure these ports are not in use:
- 8000 (API)
- 5672, 15672 (RabbitMQ)
- 5432 (PostgreSQL)
- 7474, 7687 (Neo4j)
- 9000, 9001 (MinIO)

```bash
# Windows - Check port usage
netstat -ano | findstr :8000

# Linux/macOS - Check port usage
lsof -i :8000
```

### View Logs

```bash
# View all logs
docker-compose logs

# View specific service
docker-compose logs api
docker-compose logs ocr-agent
docker-compose logs nlp-agent

# Follow logs in real-time
docker-compose logs -f
```

## Getting Help

If you're still stuck:

1. **Check logs**: `docker-compose logs`
2. **Check service status**: `docker-compose ps`
3. **Restart services**: `docker-compose down && docker-compose up -d`
4. **See troubleshooting guide**: [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)

## Summary

**For Testing Only:**
- ✅ Use Docker (no Python installation needed)
- ✅ Run `start_and_test.bat` or `./start_and_test.sh`
- ✅ Use Swagger UI for interactive testing

**For Development:**
- ✅ Fix psycopg2-binary installation
- ✅ Install all Python dependencies
- ✅ Run tests locally with pytest

---

**Most users can skip Python installation and use Docker only!**
