"""What every eval script shares: where results go, how a run is recorded, how a share is reported."""

import datetime
import hashlib
import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "results/runs"


def git_commit(path: Path) -> str | None:
    """Commit of the checkout that holds `path`, with "-dirty" when tracked files differ from it."""
    try:
        head = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return head + ("-dirty" if dirty else "")


def data_hash(*paths: str) -> str:
    """Short sha256 of the suite files, so a result says which version of the data it was measured on."""
    h = hashlib.sha256()
    for p in paths:
        h.update((ROOT / p).read_bytes())
    return h.hexdigest()[:12]


def write_run(kind: str, label: str, system: dict, suites: dict) -> Path:
    """Write results/runs/<kind>_<label>.json.

    `suites` maps a suite name to {"data": data_hash(...), "total": n, "passed": n, "failures": [...]}, where each
    failure has an "id" and, when one row stands for several occurrences, a "count".
    """
    RUNS.mkdir(parents=True, exist_ok=True)
    record = {
        "kind": kind,
        "label": label,
        "system": system,
        "date": datetime.date.today().isoformat(),
        "suites": suites,
    }
    path = RUNS / f"{kind}_{label}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def wilson(passed: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a share; unlike p ± 1.96·se it stays inside [0, 1] for small or extreme counts."""
    if total == 0:
        return 0.0, 1.0
    p = passed / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return max(0.0, centre - half), min(1.0, centre + half)


def paired(before: dict, after: dict) -> dict:
    """Items that pass after but failed before ("fixed"), and the reverse ("broken"), weighted by count."""
    b = {f["id"]: f.get("count", 1) for f in before["failures"]}
    a = {f["id"]: f.get("count", 1) for f in after["failures"]}
    return {
        "fixed": sorted(set(b) - set(a)),
        "broken": sorted(set(a) - set(b)),
        "fixed_count": sum(b[i] for i in set(b) - set(a)),
        "broken_count": sum(a[i] for i in set(a) - set(b)),
    }
