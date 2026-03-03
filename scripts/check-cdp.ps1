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
    Write-Info "正在启动 Chrome Debug 模式..."

    $chromePath = Get-ChromePath
    if (-not $chromePath) {
        throw "未找到 Chrome 浏览器，请先安装 Google Chrome。"
    }

    New-Item -ItemType Directory -Path $UserDataDir -Force | Out-Null

    $args = @(
        "--remote-debugging-port=$DebugPort",
        "--no-first-run",
        "--no-default-browser-check",
        "--user-data-dir=$UserDataDir"
    )

    Start-Process -FilePath $chromePath -ArgumentList $args | Out-Null
    Write-Info "Chrome 启动命令已执行，等待服务就绪..."

    $maxAttempts = 15
    for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
        Start-Sleep -Seconds 1
        if (Test-DebugMode) {
            Write-Info "Chrome Debug 模式已成功启动。"
            return $true
        }

        Write-Info "等待中... ($attempt/$maxAttempts)"
    }

    return $false
}

function Show-ConnectionInfo {
    Write-Info "=========================================="
    Write-Info "Chrome Debug 模式运行中"
    Write-Info "调试端口: $DebugPort"
    Write-Info "端点地址: $DebugUrl"
    Write-Info "=========================================="
}

try {
    Write-Host ""
    Write-Info "Chrome Debug 模式检查脚本 (Windows 10)"
    Write-Host ""

    if (-not (Test-IsWindows)) {
        throw "该脚本仅支持 Windows 10 环境，请在 Windows PowerShell 中运行。"
    }

    if (Test-DebugMode) {
        Write-Info "Chrome Debug 模式已在运行"
        Show-ConnectionInfo
        exit 0
    }

    Write-Warn "Chrome Debug 模式未启动"

    if (Start-ChromeDebug) {
        Show-ConnectionInfo
        exit 0
    }

    Write-Err "无法启动 Chrome Debug 模式"
    Write-Err "提示: 可能是端口被占用，请检查 9222 端口后重试。"
    exit 1
} catch {
    Write-Err $_.Exception.Message
    exit 1
}
