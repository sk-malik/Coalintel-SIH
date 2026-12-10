@echo off
title CoalIntel AI - Stop Server
echo Stopping CoalIntel AI server on port 8000...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c=Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue; if($c){$p=$c.OwningProcess; Stop-Process -Id $p -Force -ErrorAction SilentlyContinue; Write-Host 'CoalIntel AI server stopped.'}else{Write-Host 'No CoalIntel AI server is running on port 8000.'}"
pause
