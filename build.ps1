$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
python -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python -m PyInstaller --onefile --windowed --name DocklessMix --icon Dockless.ico dockless.py
exit $LASTEXITCODE
