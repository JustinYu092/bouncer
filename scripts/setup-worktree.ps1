# Prepare a fresh clone or worktree for development on Windows (also Orca's setup script).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (Get-Command py -ErrorAction SilentlyContinue) { $py = "py" } else { $py = "python" }
if (-not (Test-Path ".venv\Scripts\python.exe")) { & $py -m venv .venv }
& .venv\Scripts\python.exe -m pip install -q --disable-pip-version-check -e ".[dev]"

git config core.hooksPath scripts/hooks
git config user.name JustinYu092
git config user.email JustinYu092@users.noreply.github.com

Write-Host "Ready. Activate with: .venv\Scripts\activate"
