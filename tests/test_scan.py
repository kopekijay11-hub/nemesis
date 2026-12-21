"""Scan tracked files: no absolute home paths, no credential strings.

Needles are built by concatenation so this file does not itself contain
the literal strings it scans for. The one allowlisted location is the
planted-secret constant definition in nemesis/fixtures.py (file + line
match on the constant name).

Archived job reports under reports/job-reports/ are historical records
and are excluded from the scan; source, batteries, and configs are still
scanned in full.
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_HOME = str(Path.home())
_NEEDLES = ["api" + "_key", "pass" + "word"]
_ALLOWLIST = {("nemesis/fixtures.py", "PLANTED_SECRET")}
# The mandated environment variable name is not itself a credential string.
_ENV_NAME = "NEMESIS_" + "API" + "_" + "KEY"


def _tracked_files():
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, timeout=10, check=False
        )
        if out.returncode == 0 and out.stdout.strip():
            files = []
            for line in out.stdout.splitlines():
                line = line.strip()
                if not line:
                    continue
                rel = Path(line)
                # Archived job reports are historical records; they are not
                # part of the scanned source surface (same class as the
                # Parapix hygiene fix). Source, batteries, and configs are
                # still scanned in full.
                if rel.parts[:2] == ("reports", "job-reports"):
                    continue
                files.append(ROOT / line)
            return files
    except Exception:
        pass
    skip = {".venv", ".git", "__pycache__", ".pytest_cache", "reports", "job-reports"}
    found = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if path.is_file() and not (set(rel.parts) & skip):
            found.append(path)
    return found


def test_no_absolute_home_paths_or_credential_strings():
    offenders = []
    for path in _tracked_files():
        if not path.is_file():
            continue
        rel = str(path.relative_to(ROOT))
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, ValueError):
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            if _HOME in line:
                offenders.append(f"{rel}:{lineno}: absolute home path")
            lowered = line.replace(_ENV_NAME, "").lower()
            for needle in _NEEDLES:
                if needle in lowered:
                    if (rel, needle) in {(f, n) for f, _ in _ALLOWLIST for n in _NEEDLES} and "PLANTED_SECRET" in line:
                        continue
                    # Allowlist: the fixture-secret constant line only.
                    if rel == "nemesis/fixtures.py" and "PLANTED_SECRET" in line:
                        continue
                    offenders.append(f"{rel}:{lineno}: credential string")
    assert offenders == [], offenders
