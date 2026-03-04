[CmdletBinding()]
param(
    [int]$DebugPort = 9222,
    [string]$UserDataDir = "$env:TEMP\chrome-debug"
)

$ErrorActionPreference = "Stop"
$DebugUrl = "http://localhost:$DebugPort/json/version"

function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Green
}

function Write-Warn {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Write-Err {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Test-IsWindows {
    return [System.Environment]::OSVersion.Platform -eq [System.PlatformID]::Win32NT
}

function Test-DebugMode {
    try {
        $null = Invoke-RestMethod -Uri $DebugUrl -Method Get -TimeoutSec 2
        return $true
    } catch {
        return $false
    }
}

function Get-ChromePath {
    $candidates = @(
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
        "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
        "$env:LocalAppData\Google\Chrome\Application\chrome.exe"
    )

    foreach ($path in $candidates) {
        if ($path -and (Test-Path $path)) {
            return $path
        }
    }

    $command = Get-Command chrome.exe -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    return $null
}

function Start-ChromeDebug {
    Write-Info "Starting Chrome in debug mode..."

    $chromePath = Get-ChromePath
    if (-not $chromePath) {
        throw "Google Chrome not found. Please install Chrome first."
    }

    New-Item -ItemType Directory -Path $UserDataDir -Force | Out-Null

    $args = @(
        "--remote-debugging-port=$DebugPort",
        "--no-first-run",
        "--no-default-browser-check",
        "--user-data-dir=$UserDataDir"
    )

    Start-Process -FilePath $chromePath -ArgumentList $args | Out-Null
    Write-Info "Chrome launch command executed, waiting for debug endpoint..."

    $maxAttempts = 15
    for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
        Start-Sleep -Seconds 1
        if (Test-DebugMode) {
            Write-Info "Chrome debug mode started successfully."
            return $true
        }

        Write-Info "Waiting... ($attempt/$maxAttempts)"
    }

    return $false
}

function Show-ConnectionInfo {
    Write-Info "=========================================="
    Write-Info "Chrome debug mode is running"
    Write-Info "Debug port: $DebugPort"
    Write-Info "Endpoint: $DebugUrl"
    Write-Info "=========================================="
}

try {
    Write-Host ""
    Write-Info "Chrome debug check script (Windows 10)"
    Write-Host ""

    if (-not (Test-IsWindows)) {
        throw "This script supports Windows only. Run it in Windows PowerShell."
    }

    if (Test-DebugMode) {
        Write-Info "Chrome debug mode is already running"
        Show-ConnectionInfo
        exit 0
    }

    Write-Warn "Chrome debug mode is not running"

    if (Start-ChromeDebug) {
        Show-ConnectionInfo
        exit 0
    }

    Write-Err "Failed to start Chrome debug mode"
    Write-Err "Hint: Port 9222 may be in use. Check the port and retry."
    exit 1
} catch {
    Write-Err $_.Exception.Message
    exit 1
}
