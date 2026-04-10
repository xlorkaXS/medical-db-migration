from __future__ import annotations

from datetime import datetime

from common import get_mysql_connection, get_pg_connection
from migration_context import SOURCE_CORE_SCHEMA, SOURCE_FORMS_SCHEMA, SOURCE_USERS_SCHEMA
from project_paths import PREFLIGHT_REPORT_FILE, ensure_parent_dir


def fetch_scalar(cursor, sql: str):
    cursor.execute(sql)
    row = cursor.fetchone()
    return row[0] if row else 0


def build_report(results: dict[str, int]) -> str:
    lines = [
        "# Preflight Report",
        "",
        f"Сформирован: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "## Источники",
        "",
        f"- core schema: `{SOURCE_CORE_SCHEMA}`",
        f"- users schema: `{SOURCE_USERS_SCHEMA}`",
        f"- forms schema: `{SOURCE_FORMS_SCHEMA}`",
        "",
        "## Результаты",
        "",
        f"- orphan visits: `{results['orphan_visits']}`",
        f"- orphan diagnoses by visit: `{results['orphan_diagnoses_visit']}`",
        f"- orphan diagnoses by code: `{results['orphan_diagnoses_code']}`",
        f"- orphan diagnoses by doctor: `{results['orphan_diagnoses_doctor']}`",
        f"- orphan clinical notes by visit: `{results['orphan_notes_visit']}`",
        f"- orphan clinical notes by author: `{results['orphan_notes_author']}`",
        f"- orphan clinical notes by note type: `{results['orphan_notes_type']}`",
        f"- target visits with global unique(history_number): `{results['history_number_unique_constraint']}`",
        "",
    ]
    return "\n".join(lines)


def main():
    mysql_conn = get_mysql_connection()
    pg_conn = get_pg_connection()
    try:
        with mysql_conn.cursor() as cursor:
            orphan_visits = fetch_scalar(
                cursor,
                """
                SELECT COUNT(*)
                FROM source_core.visits v
                LEFT JOIN source_core.patients p ON p.patient_id = v.patient_id
                WHERE p.patient_id IS NULL
                """,
            )
            orphan_diagnoses_visit = fetch_scalar(
                cursor,
                """
                SELECT COUNT(*)
                FROM source_core.diagnoses d
                LEFT JOIN source_core.visits v ON v.visit_id = d.visit_id
                WHERE v.visit_id IS NULL
                """,
            )
            orphan_diagnoses_code = fetch_scalar(
                cursor,
                """
                SELECT COUNT(*)
                FROM source_core.diagnoses d
                LEFT JOIN source_core.mkb10_codes c ON c.code = d.mkb10_code
                WHERE c.code IS NULL
                """,
            )
            orphan_diagnoses_doctor = fetch_scalar(
                cursor,
                """
                SELECT COUNT(*)
                FROM source_core.diagnoses d
                LEFT JOIN source_users.users u ON u.user_id = d.doctor_id
                WHERE u.user_id IS NULL
                """,
            )
            orphan_notes_visit = fetch_scalar(
                cursor,
                """
                SELECT COUNT(*)
                FROM source_forms.clinical_notes n
                LEFT JOIN source_core.visits v ON v.visit_id = n.visit_id
                WHERE v.visit_id IS NULL
                """,
            )
            orphan_notes_author = fetch_scalar(
                cursor,
                """
                SELECT COUNT(*)
                FROM source_forms.clinical_notes n
                LEFT JOIN source_users.users u ON u.user_id = n.author_id
                WHERE u.user_id IS NULL
                """,
            )
            orphan_notes_type = fetch_scalar(
                cursor,
                """
                SELECT COUNT(*)
                FROM source_forms.clinical_notes n
                LEFT JOIN source_core.note_types t ON t.note_type_id = n.note_type_id
                WHERE t.note_type_id IS NULL
                """,
            )

        with pg_conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM information_schema.table_constraints
                WHERE table_schema = 'public'
                  AND table_name = 'visits'
                  AND constraint_type = 'UNIQUE'
                  AND constraint_name = 'visits_history_number_key'
                """
            )
            history_number_unique_constraint = cursor.fetchone()[0]

        results = {
            "orphan_visits": orphan_visits,
            "orphan_diagnoses_visit": orphan_diagnoses_visit,
            "orphan_diagnoses_code": orphan_diagnoses_code,
            "orphan_diagnoses_doctor": orphan_diagnoses_doctor,
            "orphan_notes_visit": orphan_notes_visit,
            "orphan_notes_author": orphan_notes_author,
            "orphan_notes_type": orphan_notes_type,
            "history_number_unique_constraint": history_number_unique_constraint,
        }

        report = build_report(results)
        path = ensure_parent_dir(PREFLIGHT_REPORT_FILE)
        with open(path, mode="w", encoding="utf-8") as handle:
            handle.write(report)

        print(report)
    finally:
        mysql_conn.close()
        pg_conn.close()


if __name__ == "__main__":
    main()
