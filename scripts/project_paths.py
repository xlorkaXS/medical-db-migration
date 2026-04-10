from __future__ import annotations

from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
DLQ_DIR = ARTIFACTS_DIR / "dlq"
LOGS_DIR = ARTIFACTS_DIR / "logs"
REPORTS_DIR = ARTIFACTS_DIR / "reports"
STATE_DIR = ARTIFACTS_DIR / "state"
DOCS_DIR = PROJECT_ROOT / "docs"

DLQ_FILE = DLQ_DIR / "migration_dlq_errors.csv"
FULL_MIGRATION_LOG_FILE = LOGS_DIR / "full_migration.log"
CLINICALNOTES_STATE_FILE = STATE_DIR / "clinicalnotes_state.json"
QUALITY_ISSUES_REPORT_FILE = REPORTS_DIR / "quality_issues.csv"
PREFLIGHT_REPORT_FILE = DOCS_DIR / "audits" / "preflight_report.md"


def ensure_parent_dir(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


for directory in (
    ARTIFACTS_DIR,
    DLQ_DIR,
    LOGS_DIR,
    REPORTS_DIR,
    STATE_DIR,
    DOCS_DIR / "audits",
):
    directory.mkdir(parents=True, exist_ok=True)
