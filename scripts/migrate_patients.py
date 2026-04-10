from __future__ import annotations

from common import clean_text, execute_values_batch, get_mysql_connection, get_pg_connection, sanitize_date, sanitize_datetime
from migration_context import source_core_table, target_table


def map_gender(value):
    normalized = (clean_text(value) or "unknown").lower()
    if normalized in {"male", "m", "м"}:
        return "male"
    if normalized in {"female", "f", "ж"}:
        return "female"
    return "unknown"


class PatientsMigrator:
    def __init__(self):
        self.mysql_conn = get_mysql_connection()
        self.pg_conn = get_pg_connection()

    def close(self):
        self.mysql_conn.close()
        self.pg_conn.close()

    def run(self):
        with self.mysql_conn.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT patient_id, last_name, first_name, second_name, birth_date, gender, phone, address,
                       insurance_policy, registry_created_at
                FROM {source_core_table('patients')}
                ORDER BY patient_id
                """
            )
            rows = cursor.fetchall()

        payload = [
            (
                row["patient_id"],
                clean_text(row["last_name"]) or "UNKNOWN",
                clean_text(row["first_name"]) or "UNKNOWN",
                clean_text(row["second_name"]),
                sanitize_date(row["birth_date"]),
                map_gender(row["gender"]),
                clean_text(row["phone"]),
                clean_text(row["address"]),
                clean_text(row["insurance_policy"]),
                sanitize_datetime(row["registry_created_at"]),
            )
            for row in rows
        ]

        sql = f"""
            INSERT INTO {target_table('patients')} (
                patient_id, last_name, first_name, second_name, birth_date, gender, phone, address,
                insurance_policy, created_at
            )
            VALUES %s
            ON CONFLICT (patient_id) DO UPDATE SET
                last_name = EXCLUDED.last_name,
                first_name = EXCLUDED.first_name,
                second_name = EXCLUDED.second_name,
                birth_date = EXCLUDED.birth_date,
                gender = EXCLUDED.gender,
                phone = EXCLUDED.phone,
                address = EXCLUDED.address,
                insurance_policy = EXCLUDED.insurance_policy,
                created_at = EXCLUDED.created_at
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"patients: {len(payload)}")


if __name__ == "__main__":
    migrator = PatientsMigrator()
    try:
        migrator.run()
    finally:
        migrator.close()
