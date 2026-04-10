from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from project_paths import FULL_MIGRATION_LOG_FILE, ensure_parent_dir


STEPS = [
    ("preflight", "preflight_checks.py"),
    ("reference_entities", "migrate_reference_entities.py"),
    ("patients", "migrate_patients.py"),
    ("visits", "migrate_visits.py"),
    ("diagnoses", "migrate_diagnoses.py"),
    ("clinicalnotes", "migrate_clinicalnotes.py"),
    ("quality", "refresh_quality_issues.py"),
]


def write_line(handle, message: str) -> None:
    line = f"[{datetime.now().isoformat(timespec='seconds')}] {message}"
    print(line)
    handle.write(line + "\n")
    handle.flush()


def run_step(handle, label: str, script_name: str) -> None:
    script_path = Path(__file__).resolve().parent / script_name
    write_line(handle, f"STEP START: {label}")
    completed = subprocess.run(
        [sys.executable, str(script_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.stdout:
        print(completed.stdout, end="")
        handle.write(completed.stdout)
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
        handle.write(completed.stderr)
    handle.flush()
    if completed.returncode != 0:
        raise RuntimeError(f"Step '{label}' failed with exit code {completed.returncode}")
    write_line(handle, f"STEP DONE: {label}")


def main() -> None:
    log_path = ensure_parent_dir(FULL_MIGRATION_LOG_FILE)
    with open(log_path, mode="w", encoding="utf-8") as handle:
        write_line(handle, "Full migration started.")
        for label, script_name in STEPS:
            run_step(handle, label, script_name)
        write_line(handle, "Full migration completed successfully.")


if __name__ == "__main__":
    main()
