# Ollama Setup and Tool Agent Launcher

$ErrorActionPreference = "Continue"

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "Ollama Setup & Tool Agent Launcher" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# ============================================
# Step 1: Check if Ollama is installed
# ============================================
Write-Host "[1/4] Checking if Ollama is installed..." -ForegroundColor Yellow

$ollamaPath = "$env:LOCALAPPDATA\Programs\Ollama"
$ollamaExe = "$ollamaPath\ollama.exe"
$ollamaInstalled = Test-Path $ollamaExe

if (-not $ollamaInstalled) {
    Write-Host ""
    Write-Host "❌ Ollama is NOT installed" -ForegroundColor Red
    Write-Host ""
    Write-Host "INSTALLATION REQUIRED:" -ForegroundColor Yellow
    Write-Host "1. Go to: https://ollama.com/download" -ForegroundColor Cyan
    Write-Host "2. Download and install Ollama for Windows" -ForegroundColor Cyan
    Write-Host "3. Run this script again" -ForegroundColor Cyan
    Write-Host ""
    Read-Host "Press Enter to open download page"
    Start-Process "https://ollama.com/download"
    exit 1
}

Write-Host "✓ Ollama found at: $ollamaPath" -ForegroundColor Green

# ============================================
# Step 2: Check if Ollama service is running
# ============================================
Write-Host "[2/4] Checking if Ollama service is running..." -ForegroundColor Yellow

$maxRetries = 5
$retryCount = 0
$ollamaRunning = $false

while ($retryCount -lt $maxRetries -and -not $ollamaRunning) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 2 -ErrorAction Stop
        $ollamaRunning = $true
        Write-Host "✓ Ollama service is running" -ForegroundColor Green
    } catch {
        if ($retryCount -eq 0) {
            Write-Host "⚠ Ollama service not responding, starting it..." -ForegroundColor Yellow
            # Start Ollama in background
            Start-Process $ollamaExe -WindowStyle Hidden
            Start-Sleep -Seconds 2
        } else {
            Start-Sleep -Seconds 2
        }
        $retryCount++
    }
}

if (-not $ollamaRunning) {
    Write-Host "❌ Could not start Ollama service" -ForegroundColor Red
    Write-Host "Try manually: $ollamaExe" -ForegroundColor Cyan
    Read-Host "Press Enter to continue anyway"
}

# ============================================
# Step 3: Check and pull model
# ============================================
Write-Host "[3/4] Ensuring qwen2.5:3b model is available..." -ForegroundColor Yellow

$modelCheck = & $ollamaExe list 2>&1 | Select-String "qwen2.5:3b"

if ($modelCheck) {
    Write-Host "✓ Model qwen2.5:3b is installed" -ForegroundColor Green
} else {
    Write-Host "⚠ Model not found, pulling qwen2.5:3b..." -ForegroundColor Yellow
    Write-Host "  (This may take several minutes - ~2GB download)" -ForegroundColor DarkGray
    Write-Host ""
    
    try {
        & $ollamaExe pull qwen2.5:3b
        Write-Host ""
        Write-Host "✓ Model downloaded successfully" -ForegroundColor Green
    } catch {
        Write-Host "❌ Failed to pull model" -ForegroundColor Red
        Write-Host "Try manually: ollama pull qwen2.5:3b" -ForegroundColor Cyan
        Read-Host "Press Enter to continue"
    }
}

# ============================================
# Step 4: Run tool agent
# ============================================
Write-Host ""
Write-Host "[4/4] Starting Tool Agent..." -ForegroundColor Yellow
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

python tool_agent.py

Write-Host ""
Read-Host "Press Enter to exit"
