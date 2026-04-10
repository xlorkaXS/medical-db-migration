from __future__ import annotations

from common import DLQLogger, execute_values_batch, get_mysql_connection, get_pg_connection, sanitize_datetime
from migration_context import source_core_table, target_table
from project_paths import DLQ_FILE


def normalize_diagnosis_type(value):
    normalized = (str(value).strip().lower() if value is not None else "clinical")
    allowed = {"preliminary", "clinical", "final", "comorbid"}
    return normalized if normalized in allowed else "clinical"


class DiagnosesMigrator:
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
            cursor.execute(f"SELECT visit_id FROM {target_table('visits')}")
            visit_ids = {row[0] for row in cursor.fetchall()}
            cursor.execute(f"SELECT code FROM {target_table('mkb10_codes')}")
            mkb_codes = {row[0] for row in cursor.fetchall()}
            cursor.execute(f"SELECT user_id FROM {target_table('users')}")
            user_ids = {row[0] for row in cursor.fetchall()}

        with self.mysql_conn.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT diagnosis_id, visit_id, mkb10_code, diagnosis_type, recorded_at, doctor_id
                FROM {source_core_table('diagnoses')}
                ORDER BY diagnosis_id
                """
            )
            rows = cursor.fetchall()

        payload = []
        skipped = 0
        for row in rows:
            errors = []
            if row["visit_id"] not in visit_ids:
                errors.append(f"missing visit_id={row['visit_id']}")
            if row["mkb10_code"] not in mkb_codes:
                errors.append(f"missing mkb10_code={row['mkb10_code']}")
            if row["doctor_id"] not in user_ids:
                errors.append(f"missing doctor_id={row['doctor_id']}")
            if errors:
                self.dlq.log(
                    source_core_table("diagnoses"),
                    row["diagnosis_id"],
                    "referential_integrity_error",
                    "; ".join(errors),
                    row,
                )
                skipped += 1
                continue

            payload.append(
                (
                    row["diagnosis_id"],
                    row["visit_id"],
                    row["mkb10_code"],
                    normalize_diagnosis_type(row["diagnosis_type"]),
                    sanitize_datetime(row["recorded_at"]),
                    row["doctor_id"],
                )
            )

        sql = f"""
            INSERT INTO {target_table('diagnoses')} (
                diagnosis_id, visit_id, mkb10_code, diagnosis_type, recorded_at, doctor_id
            )
            VALUES %s
            ON CONFLICT (diagnosis_id) DO UPDATE SET
                visit_id = EXCLUDED.visit_id,
                mkb10_code = EXCLUDED.mkb10_code,
                diagnosis_type = EXCLUDED.diagnosis_type,
                recorded_at = EXCLUDED.recorded_at,
                doctor_id = EXCLUDED.doctor_id
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"diagnoses: {len(payload)} inserted, {skipped} skipped to DLQ")


if __name__ == "__main__":
    migrator = DiagnosesMigrator()
    try:
        migrator.run()
    finally:
        migrator.close()
