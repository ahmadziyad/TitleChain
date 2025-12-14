# Title Chain Automation - Test Flow Script (PowerShell)
# This script tests the complete document processing flow

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Title Chain Automation System" -ForegroundColor Cyan
Write-Host "Complete Flow Test" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if API is running
Write-Host "[Checking] API status..." -ForegroundColor Green
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "✓ API is running" -ForegroundColor Green
} catch {
    Write-Host "✗ ERROR: API is not running" -ForegroundColor Red
    Write-Host "Please start the system first with: .\start_and_test.ps1" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "[1/6] Creating test property..." -ForegroundColor Green
$propertyData = @{
    property_id = "TEST-001"
    address = "123 Main St"
    city = "Springfield"
    state = "IL"
    zip_code = "62701"
} | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/api/properties" `
        -Method Post `
        -ContentType "application/json" `
        -Body $propertyData
    Write-Host "✓ Property created: $($response.property_id)" -ForegroundColor Green
} catch {
    Write-Host "⚠ Property may already exist or error occurred" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[2/6] Checking if test documents exist..." -ForegroundColor Green
if (-not (Test-Path "test_data")) {
    Write-Host "Creating test_data directory..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Path "test_data" | Out-Null
    Write-Host ""
    Write-Host "NOTE: Please place test PDF documents in the test_data folder" -ForegroundColor Yellow
    Write-Host "Expected files:" -ForegroundColor White
    Write-Host "  - test_data\deed_001.pdf" -ForegroundColor Gray
    Write-Host "  - test_data\mortgage_001.pdf" -ForegroundColor Gray
    Write-Host "  - test_data\lien_001.pdf" -ForegroundColor Gray
    Write-Host ""
    Write-Host "After adding documents, run this script again" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 0
}

Write-Host ""
Write-Host "[3/6] Uploading test documents..." -ForegroundColor Green
$pdfFiles = Get-ChildItem -Path "test_data" -Filter "*.pdf"
$count = 0

foreach ($file in $pdfFiles) {
    $count++
    Write-Host "  Uploading: $($file.Name)" -ForegroundColor Gray
    
    # Note: PowerShell's Invoke-RestMethod doesn't handle multipart/form-data well
    # Using curl if available, otherwise show manual instructions
    if (Get-Command curl -ErrorAction SilentlyContinue) {
        curl -X POST "http://localhost:8000/api/documents/upload" `
            -F "file=@test_data/$($file.Name)" `
            -F "property_id=TEST-001" `
            -F "document_type=deed"
    } else {
        Write-Host "  ⚠ curl not found. Please upload manually via Swagger UI" -ForegroundColor Yellow
        Write-Host "    http://localhost:8000/docs" -ForegroundColor Yellow
    }
    
    Start-Sleep -Seconds 2
}

if ($count -eq 0) {
    Write-Host "No PDF files found in test_data folder" -ForegroundColor Yellow
    Write-Host "Please add test documents and run again" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 0
}

Write-Host ""
Write-Host "Uploaded $count documents" -ForegroundColor Green
Write-Host ""

Write-Host "[4/6] Waiting for processing (60 seconds)..." -ForegroundColor Green
Write-Host "This allows time for OCR and NLP processing" -ForegroundColor Gray
Start-Sleep -Seconds 60

Write-Host ""
Write-Host "[5/6] Checking processing progress..." -ForegroundColor Green
try {
    $progress = Invoke-RestMethod -Uri "http://localhost:8000/api/properties/TEST-001/progress"
    $progress | ConvertTo-Json -Depth 10 | Write-Host -ForegroundColor Gray
} catch {
    Write-Host "⚠ Could not retrieve progress" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[6/6] Retrieving results..." -ForegroundColor Green

Write-Host ""
Write-Host "--- Title Chain ---" -ForegroundColor Cyan
try {
    $titleChain = Invoke-RestMethod -Uri "http://localhost:8000/api/properties/TEST-001/title-chain"
    $titleChain | ConvertTo-Json -Depth 10 | Write-Host -ForegroundColor Gray
} catch {
    Write-Host "⚠ Could not retrieve title chain" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "--- Alerts ---" -ForegroundColor Cyan
try {
    $alerts = Invoke-RestMethod -Uri "http://localhost:8000/api/properties/TEST-001/alerts"
    $alerts | ConvertTo-Json -Depth 10 | Write-Host -ForegroundColor Gray
} catch {
    Write-Host "⚠ Could not retrieve alerts" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "--- Risk Score ---" -ForegroundColor Cyan
try {
    $riskScore = Invoke-RestMethod -Uri "http://localhost:8000/api/properties/TEST-001/risk-score"
    $riskScore | ConvertTo-Json -Depth 10 | Write-Host -ForegroundColor Gray
} catch {
    Write-Host "⚠ Could not retrieve risk score" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Test Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "View detailed results:" -ForegroundColor White
Write-Host "  - Swagger UI: http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host "  - Neo4j Browser: http://localhost:7474" -ForegroundColor Yellow
Write-Host "  - RabbitMQ: http://localhost:15672" -ForegroundColor Yellow
Write-Host ""
Write-Host "Check logs:" -ForegroundColor White
Write-Host "  docker-compose logs -f" -ForegroundColor Yellow
Write-Host ""
Write-Host "For more information, see: END_USER_GUIDE.md" -ForegroundColor White
Write-Host ""

Read-Host "Press Enter to exit"
