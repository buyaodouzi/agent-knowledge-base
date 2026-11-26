# deploy/dev-server.ps1 —— 前端 dev server 的启动 / 停止 / 状态管理
#
# 为什么需要它：
#   1. `npm run dev` 是常驻前台进程，会一直占住终端（这是 Vite 的设计，属正常行为）；
#   2. Windows 上 npm 有时不转发 Ctrl+C，node 会变成孤儿进程 —— 终端看着空了，但 5173 还被占着，
#      下次启动就会自动跳到 5174 之类的端口。
#   本脚本用"独立窗口 / 隐藏窗口"启动，并提供按端口停止与状态查询，彻底避开这两个问题。
#
# 用法（在项目根目录执行）：
#   npm run dev:window      独立窗口启动（推荐，原终端立即释放）
#   npm run dev:hidden      隐藏窗口后台启动，日志写入 storage\logs\vite.log
#   npm run dev:stop        按端口停止（也能清理 Ctrl+C 留下的孤儿进程）
#   npm run dev:status      查看运行状态、PID、监听端口
#
# 也可直接调用：
#   powershell -ExecutionPolicy Bypass -File deploy\dev-server.ps1 -Action start|hidden|stop|status

param(
    [ValidateSet('start', 'hidden', 'stop', 'status')]
    [string]$Action = 'start'
)

$ErrorActionPreference = 'Stop'

$root        = Split-Path -Parent $PSScriptRoot
$frontendDir = Join-Path $root 'frontend'
$logDir      = Join-Path $root 'storage\logs'
$logFile     = Join-Path $logDir 'vite.log'

# Vite 默认用 5173；端口被占用时会自动往后找，所以要扫一段范围才找得全
$portRange = 5173..5185

function Get-DevListener {
    $found = @()
    foreach ($port in $portRange) {
        $hits = netstat -ano | Select-String (":$port\s+.*LISTENING")
        foreach ($h in $hits) {
            $procId = ($h.Line.Trim() -split '\s+')[-1]
            if ($procId -notmatch '^\d+$') { continue }
            if (@($found | Where-Object { $_.ProcessId -eq [int]$procId }).Count -gt 0) { continue }
            $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
            $started = $null
            if ($proc) {
                try { $started = $proc.StartTime } catch { $started = $null }
            }
            $name = '?'
            if ($proc) { $name = $proc.ProcessName }
            $found += [pscustomobject]@{
                Port      = $port
                ProcessId = [int]$procId
                Name      = $name
                Started   = $started
            }
        }
    }
    return $found
}

function Show-DevStatus {
    Write-Host '=== 前端 dev server 状态 ==='
    $listeners = @(Get-DevListener)
    if ($listeners.Count -eq 0) {
        Write-Host '  未运行（5173-5185 均无监听）'
        Write-Host '  启动：npm run dev:window'
    }
    else {
        foreach ($l in $listeners) {
            $s = '?'
            if ($l.Started) { $s = $l.Started.ToString('HH:mm:ss') }
            Write-Host ("  运行中 → 端口 {0}  PID {1}  进程 {2}  启动于 {3}" -f $l.Port, $l.ProcessId, $l.Name, $s)
        }
        Write-Host ''
        Write-Host '  访问： http://localhost:5173   （必须用 localhost，dev server 只监听 IPv6）'
        Write-Host '  停止： npm run dev:stop'
    }
    if (Test-Path -LiteralPath $logFile) {
        $f = Get-Item -LiteralPath $logFile
        Write-Host ("  日志： {0}（{1:N1} KB，最后写入 {2}）" -f $logFile, ($f.Length / 1KB), $f.LastWriteTime.ToString('MM-dd HH:mm:ss'))
    }
}

switch ($Action) {

    'status' { Show-DevStatus }

    'stop' {
        Write-Host '=== 停止前端 dev server ==='
        $listeners = @(Get-DevListener)
        if ($listeners.Count -eq 0) {
            Write-Host '  当前没有在运行，无需停止'
            break
        }
        foreach ($l in $listeners) {
            try {
                Stop-Process -Id $l.ProcessId -Force -ErrorAction Stop
                Write-Host ("  已停止 → 端口 {0}  PID {1}" -f $l.Port, $l.ProcessId)
            }
            catch {
                Write-Host ("  停止失败 → 端口 {0}  PID {1}：{2}" -f $l.Port, $l.ProcessId, $_.Exception.Message)
            }
        }
        Start-Sleep -Seconds 2
        $left = @(Get-DevListener)
        if ($left.Count -eq 0) { Write-Host '  端口已全部释放' }
        else { Write-Host ('  仍有 ' + $left.Count + ' 个占用未释放，请重试或手动结束进程') }
    }

    'hidden' {
        New-Item -ItemType Directory -Force -Path $logDir | Out-Null
        $inner = "Set-Location '$frontendDir'; npm run dev *> '$logFile'"
        Start-Process -FilePath 'powershell' -WindowStyle Hidden -ArgumentList @('-NoProfile', '-Command', $inner)
        Write-Host '已在隐藏窗口后台启动前端 dev server'
        Write-Host ("  日志： {0}" -f $logFile)
        Start-Sleep -Seconds 8
        $listeners = @(Get-DevListener)
        if ($listeners.Count -gt 0) { Write-Host ("  已就绪 → http://localhost:{0}/" -f $listeners[0].Port) }
        else { Write-Host '  尚未监听端口，稍后执行 npm run dev:status 查看，或直接看日志文件' }
    }

    default {
        $inner = "Set-Location '$frontendDir'; npm run dev"
        Start-Process -FilePath 'powershell' -ArgumentList @('-NoExit', '-Command', $inner)
        Write-Host '已在独立窗口启动前端 dev server（关闭那个窗口即停止）'
        Start-Sleep -Seconds 8
        $listeners = @(Get-DevListener)
        if ($listeners.Count -gt 0) { Write-Host ("  已就绪 → http://localhost:{0}/   原终端已释放" -f $listeners[0].Port) }
        else { Write-Host '  尚未监听端口，稍后执行 npm run dev:status 查看' }
    }
}