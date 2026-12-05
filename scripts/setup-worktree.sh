#!/usr/bin/env bash
# Prepare a fresh clone or worktree for development (also Orca's setup script).
set -euo pipefail
cd "$(dirname "$0")/.."

py=python3
command -v "$py" >/dev/null 2>&1 || py=python
[ -d .venv ] || "$py" -m venv .venv
if [ -x .venv/bin/python ]; then vpy=.venv/bin/python; else vpy=.venv/Scripts/python.exe; fi
"$vpy" -m pip install -q --disable-pip-version-check -e ".[dev]"

git config core.hooksPath scripts/hooks
git config user.name JustinYu092
git config user.email JustinYu092@users.noreply.github.com

echo "Ready. Activate with: source .venv/bin/activate (Windows: .venv\\Scripts\\activate)"
