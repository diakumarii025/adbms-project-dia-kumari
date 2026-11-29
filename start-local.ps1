# Restart the provisioned Windows demo or run a project virtual environment.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$cache = Join-Path $env:LOCALAPPDATA 'Temp\opencode'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = Join-Path $cache 'svpython\python.exe' }
if (-not (Test-Path $python)) { throw 'Install Python and follow the setup in README.md.' }

$uri = & $python -c "from database import db; import os; print('demo' if os.getenv('MONGO_URI') == 'mongodb://127.0.0.1:27018/' else 'configured')"
if ($uri -eq 'demo' -and -not (Get-NetTCPConnection -LocalPort 27018 -State Listen -ErrorAction SilentlyContinue)) {
    $mongod = Join-Path $cache 'mongodb-win32-x86_64-windows-8.0.12\bin\mongod.exe'
    $data = Join-Path $PSScriptRoot 'instance\mongodb'
    $log = Join-Path $PSScriptRoot 'instance\mongodb.log'
    if (-not (Test-Path $mongod) -or -not (Test-Path $data)) { throw 'The provisioned MongoDB was removed. Configure a local MongoDB or Atlas in .env and seed it as described in README.md.' }
    Start-Process $mongod -ArgumentList "--dbpath `"$data`" --bind_ip 127.0.0.1 --port 27018 --logpath `"$log`" --logappend" -WindowStyle Hidden
}
if (Get-NetTCPConnection -LocalPort 8077 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host 'Port 8077 already has a listener. Existing portal: http://127.0.0.1:8077/'
    return
}
Write-Host 'Sindh Vehicle Portal: http://127.0.0.1:8077/ (Ctrl+C to stop)'
& $python -m waitress --listen=127.0.0.1:8077 app:app
