"""QuantConnect LEAN external runner (best-effort).

LEAN is a full engine and typically runs via Docker / dotnet. ArbBot treats it as
an external process you configure and run, capturing logs for inspection.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class LeanRunResult:
    success: bool
    exit_code: int | None
    output: str


def run_lean(command: str, workdir: str | None = None, timeout_sec: int = 300) -> LeanRunResult:
    if not command.strip():
        return LeanRunResult(False, None, "No LEAN command configured.")

    cwd = Path(workdir).resolve() if workdir else None
    try:
        p = subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            shell=True,
            capture_output=True,
            text=True,
            timeout=int(timeout_sec),
        )
        out = (p.stdout or "") + ("\n" + p.stderr if p.stderr else "")
        return LeanRunResult(p.returncode == 0, p.returncode, out.strip())
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or "") + ("\n" + e.stderr if e.stderr else "")
        return LeanRunResult(False, None, f"LEAN timed out after {timeout_sec}s.\n{out}".strip())
    except Exception as e:
        return LeanRunResult(False, None, f"LEAN run failed: {e}")

