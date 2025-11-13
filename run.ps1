# Usage: .\run.ps1 <URL> [--dest .\mirror] [--concurrency auto|N] [other args]
param(
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Rest
)

$ErrorActionPreference = "Stop"

function Get-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) { return "py -3" }
    elseif (Get-Command python3 -ErrorAction SilentlyContinue) { return "python3" }
    elseif (Get-Command python -ErrorAction SilentlyContinue) { return "python" }
    else { throw "Python not found." }
}

$py = Get-Python

if (-not (Test-Path ".venv")) {
    & $py -m venv .venv
}

# Activate venv (Windows vs. Linux/macOS PowerShell Core)
if ($IsWindows) {
    . ".\.venv\Scripts\Activate.ps1"
} else {
    . "./.venv/bin/Activate.ps1"
}

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python .\main.py @Rest
