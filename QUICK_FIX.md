# Quick Fix - psycopg2-binary Installation Error

## The Error You're Seeing

```
error: subprocess-exited-with-error
× python setup.py egg_info did not run successfully.
```

This is a common Windows issue with `psycopg2-binary`.

## ✅ EASIEST SOLUTION: Skip Python Installation

**You don't need Python installed locally to test the system!**

Everything runs in Docker containers. Just use the provided scripts:

### Windows

**PowerShell (Recommended):**
```powershell
# Start the system (no Python needed)
.\start_and_test.ps1

# Test the flow
.\test_flow.ps1
```

**Command Prompt (CMD):**
```cmd
# Start the system
.\start_and_test.bat

# Test the flow
.\test_flow.bat
```

### Linux/macOS

```bash
# Make scripts executable
chmod +x start_and_test.sh test_flow.sh

# Start the system (no Python needed)
./start_and_test.sh

# Test the flow
./test_flow.sh
```

## What You Can Do Without Python

✅ Start the entire system
✅ Upload documents
✅ Process documents (OCR + NLP)
✅ View results
✅ Use Swagger UI (http://localhost:8000/docs)
✅ Use RabbitMQ UI (http://localhost:15672)
✅ Use Neo4j Browser (http://localhost:7474)
✅ Use MinIO Console (http://localhost:9001)

## If You Still Want Python Locally

### Option 1: Install Pre-built Wheel

```bash
pip install psycopg2-binary --only-binary :all:
```

### Option 2: Use Conda

```bash
conda install -c conda-forge psycopg2
pip install -r requirements.txt
```

### Option 3: Install Minimal Requirements

```bash
# Only install what's needed for testing
pip install -r requirements-docker.txt
```

## Testing Right Now

Don't wait for Python installation. Start testing immediately:

```powershell
# 1. Ensure Docker Desktop is running

# 2. Start the system
.\start_and_test.ps1  # Windows PowerShell
.\start_and_test.bat  # Windows CMD
./start_and_test.sh   # Linux/macOS

# 3. Open Swagger UI in browser
# http://localhost:8000/docs

# 4. Test the API interactively!
```

## Summary

**For Testing:** Use Docker only (no Python needed)
**For Development:** Fix Python installation using options above

See [INSTALLATION_TROUBLESHOOTING.md](INSTALLATION_TROUBLESHOOTING.md) for detailed solutions.

---

**Start testing now with Docker - no Python installation required!** 🚀
