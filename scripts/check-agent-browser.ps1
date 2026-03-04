[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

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

function Refresh-Path {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath;$env:Path"
}

function Install-NodeIfMissing {
    if (Get-Command node -ErrorAction SilentlyContinue) {
        Write-Info "Node.js already installed: $(node --version)"
        return
    }

    Write-Warn "Node.js not found, installing Node.js LTS..."

    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "winget not found. Install Node.js LTS manually first."
    }

    winget install --id OpenJS.NodeJS.LTS --silent --accept-source-agreements --accept-package-agreements
    Refresh-Path

    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        throw "Node.js still unavailable after install. Restart terminal and retry."
    }

    Write-Info "Node.js installed: $(node --version)"
}

function Install-AgentBrowser {
    if (Get-Command agent-browser -ErrorAction SilentlyContinue) {
        Write-Info "agent-browser already installed, skipping install"
        return
    }

    Write-Warn "agent-browser not found, installing globally..."

    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        throw "npm not available. Verify Node.js installation."
    }

    npm install -g agent-browser
    Refresh-Path

    if (-not (Get-Command agent-browser -ErrorAction SilentlyContinue)) {
        throw "agent-browser command not found after install. Restart terminal and retry."
    }

    Write-Info "agent-browser installed successfully"
}

try {
    Write-Host ""
    Write-Info "agent-browser environment check script (Windows 10)"
    Write-Host ""

    if (-not (Test-IsWindows)) {
        throw "This script supports Windows only. Run it in Windows PowerShell."
    }

    Install-NodeIfMissing
    Install-AgentBrowser
    exit 0
} catch {
    Write-Err $_.Exception.Message
    exit 1
}
