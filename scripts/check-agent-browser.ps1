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
        Write-Info "Node.js 已安装: $(node --version)"
        return
    }

    Write-Warn "Node.js 未安装，开始安装 Node.js LTS..."

    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "未检测到 winget，无法自动安装 Node.js。请先手动安装 Node.js LTS。"
    }

    winget install --id OpenJS.NodeJS.LTS --silent --accept-source-agreements --accept-package-agreements
    Refresh-Path

    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        throw "Node.js 安装后仍不可用，请重启终端后重试。"
    }

    Write-Info "Node.js 安装成功: $(node --version)"
}

function Install-AgentBrowser {
    if (Get-Command agent-browser -ErrorAction SilentlyContinue) {
        Write-Info "agent-browser 已安装，跳过安装步骤"
        return
    }

    Write-Warn "agent-browser 未安装，开始全局安装..."

    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        throw "npm 不可用，请确认 Node.js 安装完整。"
    }

    npm install -g agent-browser
    Refresh-Path

    if (-not (Get-Command agent-browser -ErrorAction SilentlyContinue)) {
        throw "agent-browser 安装后未找到命令，请重启终端后再试。"
    }

    Write-Info "agent-browser 安装成功"
}

try {
    Write-Host ""
    Write-Info "agent-browser 环境检查脚本 (Windows 10)"
    Write-Host ""

    if (-not (Test-IsWindows)) {
        throw "该脚本仅支持 Windows 10 环境，请在 Windows PowerShell 中运行。"
    }

    Install-NodeIfMissing
    Install-AgentBrowser
    exit 0
} catch {
    Write-Err $_.Exception.Message
    exit 1
}
