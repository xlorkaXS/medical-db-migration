from __future__ import annotations

from common import get_pg_connection, write_csv_report
from migration_context import target_table, tech_table
from project_paths import QUALITY_ISSUES_REPORT_FILE


class QualityIssuesRefresher:
    def __init__(self):
        self.pg_conn = get_pg_connection()

    def close(self):
        self.pg_conn.close()

    def ensure_table(self):
        with self.pg_conn.cursor() as cursor:
            cursor.execute(
                f"""
                CREATE SCHEMA IF NOT EXISTS tech;
                CREATE TABLE IF NOT EXISTS {tech_table('data_quality_issues')} (
                    issue_id bigserial PRIMARY KEY,
                    entity_name varchar(100) NOT NULL,
                    entity_id varchar(100) NOT NULL,
                    issue_code varchar(100) NOT NULL,
                    severity varchar(20) NOT NULL,
                    issue_details text NULL,
                    detected_at timestamp without time zone NOT NULL DEFAULT now(),
                    CONSTRAINT data_quality_issues_unique UNIQUE (entity_name, entity_id, issue_code)
                )
                """
            )
        self.pg_conn.commit()

    def refresh(self):
        self.ensure_table()
        with self.pg_conn.cursor() as cursor:
            cursor.execute(f"DELETE FROM {tech_table('data_quality_issues')}")
            cursor.execute(
                f"""
                INSERT INTO {tech_table('data_quality_issues')} (
                    entity_name, entity_id, issue_code, severity, issue_details
                )
                SELECT
                    'patients',
                    patient_id::text,
                    'future_birth_date',
                    'warning',
                    'birth_date is in the future and was preserved from the source registry'
                FROM {target_table('patients')}
                WHERE birth_date > CURRENT_DATE
                """
            )
            cursor.execute(
                f"""
                INSERT INTO {tech_table('data_quality_issues')} (
                    entity_name, entity_id, issue_code, severity, issue_details
                )
                SELECT
                    'patients',
                    patient_id::text,
                    'unknown_gender',
                    'info',
                    'gender could not be resolved reliably from source data'
                FROM {target_table('patients')}
                WHERE gender = 'unknown'
                """
            )
            cursor.execute(
                f"""
                INSERT INTO {tech_table('data_quality_issues')} (
                    entity_name, entity_id, issue_code, severity, issue_details
                )
                SELECT
                    'visits',
                    visit_id::text,
                    'open_visit',
                    'info',
                    'end_datetime is NULL and visit remains open in target model'
                FROM {target_table('visits')}
                WHERE end_datetime IS NULL
                """
            )
            cursor.execute(
                f"""
                INSERT INTO {tech_table('data_quality_issues')} (
                    entity_name, entity_id, issue_code, severity, issue_details
                )
                SELECT
                    'clinicalnotes',
                    note_id::text,
                    'short_note_text',
                    'warning',
                    'note_text is shorter than 30 characters'
                FROM {target_table('clinicalnotes')}
                WHERE length(note_text) < 30
                """
            )
        self.pg_conn.commit()

        with self.pg_conn.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT entity_name, entity_id, issue_code, severity, issue_details
                FROM {tech_table('data_quality_issues')}
                ORDER BY entity_name, entity_id, issue_code
                """
            )
            rows = cursor.fetchall()

        report_rows = [
            {
                "entity_name": row[0],
                "entity_id": row[1],
                "issue_code": row[2],
                "severity": row[3],
                "issue_details": row[4],
            }
            for row in rows
        ]
        write_csv_report(
            QUALITY_ISSUES_REPORT_FILE,
            ["entity_name", "entity_id", "issue_code", "severity", "issue_details"],
            report_rows,
        )
        print(f"quality issues: {len(report_rows)}")


if __name__ == "__main__":
    refresher = QualityIssuesRefresher()
    try:
        refresher.refresh()
    finally:
        refresher.close()
