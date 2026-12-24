# Simple Ollama Setup - No Downloads Required

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  OLLAMA SETUP ASSISTANT"
Write-Host "========================================" -ForegroundColor Green
Write-Host ""

$ollamaPath = "$env:LOCALAPPDATA\Programs\Ollama"
$ollamaExe = "$ollamaPath\ollama.exe"

# ========================================
# Check if Ollama is installed
# ========================================
Write-Host "[STEP 1] Checking if Ollama is installed..."

if (Test-Path $ollamaExe) {
    Write-Host "[OK] Ollama is installed at: $ollamaPath" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "[REQUIRED] Please install Ollama manually:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Option 1: Use Windows Package Manager (Windows 11)" -ForegroundColor Cyan
    Write-Host "  winget install Ollama.Ollama" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Option 2: Download installer" -ForegroundColor Cyan
    Write-Host "  https://ollama.ai/download/windows" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Option 3: Use Chocolatey (if installed)" -ForegroundColor Cyan
    Write-Host "  choco install ollama" -ForegroundColor Gray
    Write-Host ""
    Write-Host "After installing, run this script again." -ForegroundColor Yellow
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "[STEP 2] Checking if Ollama service is running..."

# Try to connect
$maxRetries = 3
$retryCount = 0
$serviceRunning = $false

while ($retryCount -lt $maxRetries -and -not $serviceRunning) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 1 -ErrorAction Stop
        $serviceRunning = $true
    }
    catch {
        $retryCount++
        if ($retryCount -lt $maxRetries) {
            Start-Sleep -Seconds 1
        }
    }
}

if (-not $serviceRunning) {
    Write-Host "[STARTING] Launching Ollama service..."
    Start-Process $ollamaExe -WindowStyle Hidden
    
    Write-Host "Waiting for service to start..."
    $waitCount = 0
    $maxWait = 30
    
    while ($waitCount -lt $maxWait -and -not $serviceRunning) {
        Start-Sleep -Seconds 1
        try {
            $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 1 -ErrorAction Stop
            $serviceRunning = $true
        }
        catch {}
        $waitCount++
        if ($waitCount % 5 -eq 0) {
            Write-Host "  Still waiting... ($waitCount/$maxWait seconds)"
        }
    }
}

if ($serviceRunning) {
    Write-Host "[OK] Ollama service is running" -ForegroundColor Green
} else {
    Write-Host "[ERROR] Could not connect to Ollama service" -ForegroundColor Red
    Write-Host "Make sure Ollama is running: $ollamaExe" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "[STEP 3] Checking for qwen2.5:3b model..."

try {
    $models = & $ollamaExe list 2>&1 | Out-String
    if ($models -match "qwen2.5:3b") {
        Write-Host "[OK] Model is already installed" -ForegroundColor Green
    } else {
        Write-Host "[DOWNLOADING] Pulling qwen2.5:3b model..."
        Write-Host "This will take 5-15 minutes (2GB download)" -ForegroundColor Yellow
        & $ollamaExe pull qwen2.5:3b
        Write-Host "[OK] Model downloaded" -ForegroundColor Green
    }
}
catch {
    Write-Host "[WARNING] Could not verify model, will try to pull on first use" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  LAUNCHING TOOL AGENT"
Write-Host "========================================" -ForegroundColor Green
Write-Host ""

python tool_agent.py

Write-Host ""
Read-Host "Press Enter to exit"
