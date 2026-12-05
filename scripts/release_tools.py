"""Small helpers for the release workflows.

python scripts/release_tools.py samples            # labeled samples in corpus/
python scripts/release_tools.py samples-at v0.1.0  # same, at a git tag
python scripts/release_tools.py version            # current version
python scripts/release_tools.py bump patch         # 0.1.0 -> 0.1.1 everywhere
python scripts/release_tools.py set 0.2.0
python scripts/release_tools.py notes 0.1.0        # that version's CHANGELOG section
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
INIT = ROOT / "src" / "bouncer" / "__init__.py"
PLUGIN = ROOT / "plugin" / ".claude-plugin" / "plugin.json"
CHANGELOG = ROOT / "CHANGELOG.md"
LABELS = "corpus/labels.yaml"


def count_samples(text: str) -> int:
    data = yaml.safe_load(text) or {}
    return len(data)


def version() -> str:
    return re.search(r'^version = "([^"]+)"', PYPROJECT.read_text(), re.M).group(1)


def set_version(new: str) -> None:
    if not re.fullmatch(r"\d+\.\d+\.\d+", new):
        raise SystemExit(f"bad version {new!r}")
    PYPROJECT.write_text(
        re.sub(
            r'^version = "[^"]+"', f'version = "{new}"', PYPROJECT.read_text(), count=1, flags=re.M
        )
    )
    INIT.write_text(
        re.sub(r'__version__ = "[^"]+"', f'__version__ = "{new}"', INIT.read_text(), count=1)
    )
    data = json.loads(PLUGIN.read_text())
    data["version"] = new
    PLUGIN.write_text(json.dumps(data, indent=2) + "\n")


def bump(part: str) -> str:
    major, minor, patch = map(int, version().split("."))
    new = {
        "major": f"{major + 1}.0.0",
        "minor": f"{major}.{minor + 1}.0",
        "patch": f"{major}.{minor}.{patch + 1}",
    }[part]
    set_version(new)
    return new


def release_changelog(v: str, new_samples: str, today: str | None = None) -> None:
    """Turn the [Unreleased] section into this version's section.

    The auto-release line about new samples goes first; the items people wrote
    under [Unreleased] follow. An empty [Unreleased] heading stays on top so the
    next change has somewhere to go.
    """
    import datetime

    date = today or datetime.date.today().isoformat()
    head = f"## [{v}] - {date}\n\n- {new_samples} new labeled samples in the corpus, with the rules they needed.\n"
    text = CHANGELOG.read_text() if CHANGELOG.exists() else "# Changelog\n"
    m = re.search(r"^## \[Unreleased\]\n+(.*?)(?=^## |\Z)", text, re.S | re.M)
    if m:
        items = m.group(1).strip()
        section = "## [Unreleased]\n\n" + head + (items + "\n" if items else "") + "\n"
        text = text[: m.start()] + section + text[m.end() :]
    else:
        first = text.find("\n## ")
        cut = first + 1 if first != -1 else len(text)
        text = text[:cut].rstrip("\n") + "\n\n## [Unreleased]\n\n" + head + "\n" + text[cut:]
    CHANGELOG.write_text(text)


def notes(v: str) -> str:
    text = CHANGELOG.read_text() if CHANGELOG.exists() else ""
    m = re.search(rf"^## \[?{re.escape(v)}\]?.*?\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return (m.group(1).strip() if m else "") or "See the commit history."


def main(argv) -> int:
    cmd, *rest = argv or ["version"]
    if cmd == "samples":
        print(count_samples((ROOT / LABELS).read_text()))
    elif cmd == "samples-at":
        out = subprocess.run(
            ["git", "show", f"{rest[0]}:{LABELS}"], cwd=ROOT, capture_output=True, text=True
        )
        print(count_samples(out.stdout) if out.returncode == 0 else 0)
    elif cmd == "version":
        print(version())
    elif cmd == "bump":
        print(bump(rest[0] if rest else "patch"))
    elif cmd == "set":
        set_version(rest[0])
        print(rest[0])
    elif cmd == "changelog":
        release_changelog(rest[0], rest[1] if len(rest) > 1 else "?")
    elif cmd == "notes":
        print(notes(rest[0]))
    else:
        raise SystemExit(f"unknown command {cmd!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
