from __future__ import annotations

from common import DLQLogger, clean_text, execute_values_batch, get_mysql_connection, get_pg_connection, sanitize_datetime
from migration_context import source_core_table, target_table
from project_paths import DLQ_FILE


def normalize_visit_type(value):
    normalized = (clean_text(value) or "outpatient").lower()
    mapping = {
        "inpatient": "inpatient",
        "outpatient": "outpatient",
        "emergency": "emergency",
    }
    return mapping.get(normalized, "outpatient")


class VisitsMigrator:
    def __init__(self):
        self.mysql_conn = get_mysql_connection()
        self.pg_conn = get_pg_connection()
        self.dlq = DLQLogger(DLQ_FILE)

    def close(self):
        self.mysql_conn.close()
        self.pg_conn.close()
        self.dlq.close()

    def run(self):
        with self.pg_conn.cursor() as cursor:
            cursor.execute(f"SELECT patient_id FROM {target_table('patients')}")
            target_patient_ids = {row[0] for row in cursor.fetchall()}

        with self.mysql_conn.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT visit_id, patient_id, department_id, history_number, visit_type, start_datetime,
                       end_datetime, referring_organization
                FROM {source_core_table('visits')}
                ORDER BY visit_id
                """
            )
            rows = cursor.fetchall()

        payload = []
        skipped = 0
        for row in rows:
            if row["patient_id"] not in target_patient_ids:
                self.dlq.log(
                    source_core_table("visits"),
                    row["visit_id"],
                    "missing_patient",
                    f"patient_id {row['patient_id']} is absent in target patients",
                    row,
                )
                skipped += 1
                continue

            payload.append(
                (
                    row["visit_id"],
                    row["patient_id"],
                    row["department_id"],
                    clean_text(row["history_number"]) or f"SYN-{row['visit_id']}",
                    normalize_visit_type(row["visit_type"]),
                    sanitize_datetime(row["start_datetime"]),
                    sanitize_datetime(row["end_datetime"]) if row["end_datetime"] else None,
                    clean_text(row["referring_organization"]),
                )
            )

        sql = f"""
            INSERT INTO {target_table('visits')} (
                visit_id, patient_id, department_id, history_number, visit_type, start_datetime,
                end_datetime, referring_organization
            )
            VALUES %s
            ON CONFLICT (visit_id) DO UPDATE SET
                patient_id = EXCLUDED.patient_id,
                department_id = EXCLUDED.department_id,
                history_number = EXCLUDED.history_number,
                visit_type = EXCLUDED.visit_type,
                start_datetime = EXCLUDED.start_datetime,
                end_datetime = EXCLUDED.end_datetime,
                referring_organization = EXCLUDED.referring_organization
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"visits: {len(payload)} inserted, {skipped} skipped to DLQ")


if __name__ == "__main__":
    migrator = VisitsMigrator()
    try:
        migrator.run()
    finally:
        migrator.close()
