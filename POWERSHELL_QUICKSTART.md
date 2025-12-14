# PowerShell Quick Start Guide

Quick guide for running the Title Chain Automation System in PowerShell.

## The Issue You Encountered

When you ran `start_and_test.bat` in PowerShell, you got:
```
The term 'start_and_test.bat' is not recognized...
```

This happens because PowerShell requires a different syntax for running scripts.

## ✅ Solution: Use PowerShell Scripts

I've created PowerShell versions of all scripts for you!

### Start the System

```powershell
.\start_and_test.ps1
```

### Test the Flow

```powershell
.\test_flow.ps1
```

## Step-by-Step Instructions

### 1. Open PowerShell

- Press `Windows + X`
- Select "Windows PowerShell" or "Terminal"

### 2. Navigate to Project Directory

```powershell
cd C:\Master\Data_Science_Quick_Guide\Project\Agents\TitleChain
```

### 3. Run the Start Script

```powershell
.\start_and_test.ps1
```

**If you get an execution policy error:**
```powershell
# Allow script execution (one-time setup)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then run the script again
.\start_and_test.ps1
```

### 4. Wait for System to Start

The script will:
- ✅ Start Docker containers
- ✅ Initialize databases
- ✅ Start API and agents
- ✅ Verify system health

### 5. Test the Flow

```powershell
.\test_flow.ps1
```

This will:
- Create a test property
- Upload documents (from `test_data` folder)
- Wait for processing
- Display results

## Alternative: Use Command Prompt

If you prefer CMD over PowerShell:

```cmd
# Open Command Prompt (not PowerShell)
# Then run:
.\start_and_test.bat
.\test_flow.bat
```

## What Each Script Does

### start_and_test.ps1
- Checks Docker is running
- Starts infrastructure (RabbitMQ, PostgreSQL, Neo4j, MinIO)
- Initializes databases
- Starts application (API, OCR agent, NLP agent)
- Verifies system health
- Shows next steps

### test_flow.ps1
- Creates a test property
- Uploads PDF documents from `test_data` folder
- Waits for processing
- Retrieves and displays:
  - Title chain
  - Alerts
  - Risk score

## Useful PowerShell Commands

### Check Docker Status
```powershell
docker ps
```

### View Logs
```powershell
docker-compose logs -f
```

### Check Service Status
```powershell
docker-compose ps
```

### Stop System
```powershell
docker-compose down
```

### Restart a Service
```powershell
docker-compose restart api
```

## Testing Without Scripts

You can also test manually using PowerShell:

### Health Check
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/health"
```

### Create Property
```powershell
$body = @{
    property_id = "TEST-001"
    address = "123 Main St"
    city = "Springfield"
    state = "IL"
    zip_code = "62701"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/properties" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

### Get Title Chain
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/properties/TEST-001/title-chain"
```

### Get Alerts
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/properties/TEST-001/alerts"
```

### Get Risk Score
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/properties/TEST-001/risk-score"
```

## Using Swagger UI (Easiest)

Instead of command line, use the interactive web interface:

1. Start the system:
   ```powershell
   .\start_and_test.ps1
   ```

2. Open browser to:
   ```
   http://localhost:8000/docs
   ```

3. Test all endpoints interactively!

## Troubleshooting

### Execution Policy Error

```powershell
# Error: "cannot be loaded because running scripts is disabled"

# Solution: Allow script execution
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Docker Not Running

```powershell
# Error: "Docker is not running"

# Solution: Start Docker Desktop
# Look for Docker icon in system tray
# If not running, start Docker Desktop application
```

### Port Already in Use

```powershell
# Check what's using port 8000
Get-NetTCPConnection -LocalPort 8000

# Stop the process or use different port
```

### Script Not Found

```powershell
# Error: "The term '.\start_and_test.ps1' is not recognized"

# Solution: Make sure you're in the correct directory
Get-Location  # Check current directory
cd C:\Master\Data_Science_Quick_Guide\Project\Agents\TitleChain

# Verify script exists
Get-ChildItem *.ps1
```

## Quick Reference

```powershell
# Start system
.\start_and_test.ps1

# Test flow
.\test_flow.ps1

# Check status
docker-compose ps

# View logs
docker-compose logs -f

# Stop system
docker-compose down

# Open Swagger UI
Start-Process "http://localhost:8000/docs"

# Open RabbitMQ
Start-Process "http://localhost:15672"

# Open Neo4j
Start-Process "http://localhost:7474"

# Open MinIO
Start-Process "http://localhost:9001"
```

## Summary

**For PowerShell users:**
- ✅ Use `.\start_and_test.ps1` (not `.bat`)
- ✅ Use `.\test_flow.ps1` (not `.bat`)
- ✅ Prefix with `.\` to run scripts
- ✅ Set execution policy if needed

**For CMD users:**
- ✅ Use `.\start_and_test.bat`
- ✅ Use `.\test_flow.bat`

---

**You're now ready to test the system in PowerShell!** 🚀

For detailed documentation, see [END_USER_GUIDE.md](END_USER_GUIDE.md)
