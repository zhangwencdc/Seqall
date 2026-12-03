# Seqall installer for Windows (PowerShell)
$ErrorActionPreference = 'Stop'

Write-Host '==> Seqall installer (Windows)'

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host 'ERROR: python not found. Install Python >= 3.7 from python.org first.' -ForegroundColor Red
    exit 1
}

Write-Host '==> Installing seqall (editable)'
python -m pip install --upgrade pip
python -m pip install -e .

Write-Host '==> Checking / installing bioinformatics dependencies'
try { seqall env --install } catch { Write-Host 'WARN: some dependencies could not be installed automatically; see README.' }

Write-Host '==> Done. Try: seqall env'