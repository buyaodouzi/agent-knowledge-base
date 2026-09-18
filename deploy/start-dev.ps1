# deploy/start-dev.ps1 —— 本地一键启动开发环境：MySQL 检查 → 后端 uvicorn → 前端 vite。
#
# 用法（在项目根目录执行，两种等价）：
#     npm run start:all
#     powershell -ExecutionPolicy Bypass -File deploy\start-dev.ps1
#
# 可选参数：
#     -SkipDb        跳过 MySQL 检查/启动
#     -BackendOnly   只启动后端，不启动前端
#
# 几点说明：
# 1. 本机未安装 Docker 时会自动跳过容器启动，沿用系统里已装好的 MySQL 服务。
# 2. 直接用 backend\.venv\Scripts\python.exe 运行，不依赖"激活虚拟环境"这一步。
# 3. 用 Windows PowerShell（powershell.exe）拉起子窗口：本机只装了 PowerShell 5.1，没有 pwsh。
# 4. 后端接口要能正常提供服务，前提是 app/main.py 已实现并导出 app 对象。

param(
    [switch]$SkipDb,
    [switch]$BackendOnly
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $root 'backend\.venv\Scripts\python.exe'
$frontendDir = Join-Path $root 'frontend'

Write-Host '=== 环境检查 ==='

if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host "  [错误] 找不到后端虚拟环境：$venvPython"
    Write-Host '         创建方法（在项目根目录执行）：'
    Write-Host '           python -m venv backend\.venv'
    Write-Host '           backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt'
    exit 1
}
Write-Host '  后端虚拟环境 OK'

if (-not $SkipDb) {
    $docker = Get-Command docker -ErrorAction SilentlyContinue
    if ($docker) {
        Write-Host '[1/3] 启动 MySQL 容器 ...'
        docker compose -f (Join-Path $PSScriptRoot 'docker-compose.yml') up -d
    }
    else {
        Write-Host '[1/3] 未检测到 Docker，跳过容器启动，沿用本机已安装的 MySQL 服务。'
        Write-Host '      若 MySQL 没在运行，请先手动启动（本机示例服务名：MySQL84）。'
    }
}
else {
    Write-Host '[1/3] 已指定 -SkipDb，跳过 MySQL 步骤。'
}

Write-Host '[2/3] 启动后端 uvicorn（127.0.0.1:8000）...'
Start-Process -FilePath 'powershell' -ArgumentList @(
    '-NoExit', '-Command',
    "Set-Location '$root\backend'; & '$venvPython' -m uvicorn app.main:app --reload --port 8000"
)

if (-not $BackendOnly) {
    if (-not (Test-Path -LiteralPath (Join-Path $frontendDir 'node_modules'))) {
        Write-Host '  [警告] 前端依赖未安装，先跳过前端启动。请执行：npm run fe:install'
    }
    else {
        Write-Host '[3/3] 启动前端 vite（5173）...'
        Start-Process -FilePath 'powershell' -ArgumentList @(
            '-NoExit', '-Command',
            "Set-Location '$frontendDir'; npm run dev"
        )
    }
}
else {
    Write-Host '[3/3] 已指定 -BackendOnly，跳过前端启动。'
}

Write-Host ''
Write-Host '启动完成：'
Write-Host '  后端接口文档  http://127.0.0.1:8000/docs'
Write-Host '  前端页面      http://localhost:5173   （注意用 localhost，dev server 只监听 IPv6）'
