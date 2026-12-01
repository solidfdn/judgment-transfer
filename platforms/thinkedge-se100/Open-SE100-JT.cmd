@echo off
setlocal
title Judgment Transfer - SE100
set "JT_URL=http://localhost:8090/?lang=ja"
set "JT_HEALTH=http://127.0.0.1:8090/api/v1/health"
if not defined JT_SE100_HOST (
    echo Set JT_SE100_HOST to the SE100 address in PowerShell.
    exit /b 2
)
if not defined JT_SE100_USER (
    echo Set JT_SE100_USER to the SE100 SSH user in PowerShell.
    exit /b 2
)
where.exe ssh.exe >nul 2>&1
if errorlevel 1 (
    echo Windows OpenSSH Client is required.
    pause
    exit /b 1
)

powershell.exe -NoLogo -NoProfile -Command "try { $jt = Invoke-RestMethod -Uri $env:JT_HEALTH -TimeoutSec 1 -ErrorAction Stop; if ($jt.mode -eq 'LOCAL_OV' -and $jt.status -eq 'ok') { Start-Process $env:JT_URL; exit 0 } } catch {} ; exit 1"
if not errorlevel 1 exit /b 0

echo Enter the SE100 password when prompted. Keep this window open while using JT.
start "" /b powershell.exe -NoLogo -NoProfile -Command "for ($attempt = 0; $attempt -lt 90; $attempt++) { try { $jt = Invoke-RestMethod -Uri $env:JT_HEALTH -TimeoutSec 1 -ErrorAction Stop; if ($jt.mode -eq 'LOCAL_OV' -and $jt.status -eq 'ok') { Start-Process $env:JT_URL; exit 0 } } catch {}; Start-Sleep -Seconds 2 }"
ssh.exe -NT -o ConnectTimeout=8 -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -L 127.0.0.1:8090:/run/jt-se100-workspace/jt.sock "%JT_SE100_USER%@%JT_SE100_HOST%"
if errorlevel 1 (
    echo The connection to %JT_SE100_HOST% could not be opened or was lost.
    echo Check that the SE100 is on and confirm its IP address before retrying.
    pause
    exit /b 1
)
