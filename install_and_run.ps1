# Complete Ollama Setup and Tool Agent Launcher - All in One

$ErrorActionPreference = "SilentlyContinue"
$WarningPreference = "SilentlyContinue"

Write-Host ""
Write-Host "========================================"
Write-Host "  COMPLETE OLLAMA SETUP & RUN"
Write-Host "========================================"
Write-Host ""

# STEP 1: Download and Install Ollama
Write-Host "[1/5] Checking Ollama installation..."

$ollamaPath = "$env:LOCALAPPDATA\Programs\Ollama"
$ollamaExe = "$ollamaPath\ollama.exe"

if (-not (Test-Path $ollamaExe)) {
    Write-Host "[WARNING] Ollama not installed. Downloading..."
    
    $downloadPath = "$env:TEMP\OllamaSetup.exe"
    $url = "https://ollama.ai/download/OllamaSetup.exe"
    
    try {
        Write-Host "  Downloading from: $url"
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        (New-Object System.Net.WebClient).DownloadFile($url, $downloadPath)
        
        Write-Host "  Running installer..."
        Start-Process $downloadPath -Wait
        
        Start-Sleep -Seconds 3
        
        if (Test-Path $ollamaExe) {
            Write-Host "[SUCCESS] Ollama installed"
        } else {
            Write-Host "[ERROR] Installation failed"
            Read-Host "Press Enter to exit"
            exit 1
        }
    }
    catch {
        Write-Host "[ERROR] Download failed: $_"
        Write-Host "Manual: https://ollama.ai/download"
        Read-Host "Press Enter to exit"
        exit 1
    }
} else {
    Write-Host "[SUCCESS] Ollama already installed"
}

# STEP 2: Start Ollama Service
Write-Host "[2/5] Starting Ollama service..."

$isRunning = $false
try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 1 -ErrorAction Stop
    $isRunning = $true
}
catch {}

if (-not $isRunning) {
    Write-Host "  Launching Ollama..."
    Start-Process $ollamaExe -WindowStyle Hidden
    
    $maxAttempts = 30
    $attempt = 0
    $serviceReady = $false
    
    while ($attempt -lt $maxAttempts -and -not $serviceReady) {
        Start-Sleep -Seconds 1
        try {
            $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 1 -ErrorAction Stop
            $serviceReady = $true
        }
        catch {}
        $attempt++
        Write-Host "  Waiting for service... ($attempt/$maxAttempts)"
    }
    
    if ($serviceReady) {
        Write-Host "[SUCCESS] Ollama service started"
    } else {
        Write-Host "[ERROR] Ollama service failed to start"
        Read-Host "Press Enter to exit"
        exit 1
    }
} else {
    Write-Host "[SUCCESS] Ollama service is running"
}

# STEP 3: Pull Model
Write-Host "[3/5] Checking model: qwen2.5:3b..."

try {
    $models = & $ollamaExe list 2>&1
    if ($models -match "qwen2.5:3b") {
        Write-Host "[SUCCESS] Model qwen2.5:3b is available"
    } else {
        Write-Host "  Downloading model (this may take 5-10 minutes)..."
        & $ollamaExe pull qwen2.5:3b
        Write-Host "[SUCCESS] Model downloaded"
    }
}
catch {
    Write-Host "[WARNING] Could not verify model, continuing..."
}

# STEP 4: Verify Connection
Write-Host "[4/5] Verifying Ollama connection..."

$retries = 0
$connected = $false

while ($retries -lt 5 -and -not $connected) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 2 -ErrorAction Stop
        $connected = $true
    }
    catch {
        $retries++
        Start-Sleep -Seconds 1
    }
}

if ($connected) {
    Write-Host "[SUCCESS] Connected to Ollama"
} else {
    Write-Host "[ERROR] Cannot connect to Ollama"
    Read-Host "Press Enter to exit"
    exit 1
}

# STEP 5: Run Tool Agent
Write-Host "[5/5] Launching Tool Agent..."
Write-Host ""
Write-Host "========================================"
Write-Host ""

python tool_agent.py

Write-Host ""
Read-Host "Press Enter to exit"
