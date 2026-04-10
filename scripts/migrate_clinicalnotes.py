from __future__ import annotations

import json

from common import CHUNK_SIZE, DLQLogger, clean_text, execute_values_batch, get_mysql_connection, get_pg_connection, sanitize_datetime
from migration_context import source_forms_table, target_table
from project_paths import CLINICALNOTES_STATE_FILE, DLQ_FILE, ensure_parent_dir


class ClinicalNotesMigrator:
    def __init__(self):
        self.mysql_conn = get_mysql_connection()
        self.pg_conn = get_pg_connection()
        self.dlq = DLQLogger(DLQ_FILE)
        self.state_path = ensure_parent_dir(CLINICALNOTES_STATE_FILE)
        self.last_note_id = self._load_state()

    def close(self):
        self._save_state()
        self.mysql_conn.close()
        self.pg_conn.close()
        self.dlq.close()

    def _load_state(self) -> int:
        if not self.state_path.exists():
            return 0
        try:
            with open(self.state_path, mode="r", encoding="utf-8") as handle:
                payload = json.load(handle)
            return int(payload.get("last_note_id", 0))
        except (OSError, ValueError, json.JSONDecodeError):
            return 0

    def _save_state(self) -> None:
        with open(self.state_path, mode="w", encoding="utf-8") as handle:
            json.dump({"last_note_id": self.last_note_id}, handle, ensure_ascii=False, indent=2)

    def run(self):
        with self.pg_conn.cursor() as cursor:
            cursor.execute(f"SELECT visit_id FROM {target_table('visits')}")
            visit_ids = {row[0] for row in cursor.fetchall()}
            cursor.execute(f"SELECT note_type_id FROM {target_table('clinicalnotetypes')}")
            note_type_ids = {row[0] for row in cursor.fetchall()}
            cursor.execute(f"SELECT user_id FROM {target_table('users')}")
            user_ids = {row[0] for row in cursor.fetchall()}

        inserted_total = 0
        skipped_total = 0

        while True:
            with self.mysql_conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT note_id, visit_id, note_type_id, section_name, note_text, recorded_at, author_id
                    FROM {source_forms_table('clinical_notes')}
                    WHERE note_id > %s
                    ORDER BY note_id
                    LIMIT %s
                    """,
                    (self.last_note_id, CHUNK_SIZE),
                )
                rows = cursor.fetchall()

            if not rows:
                break

            payload = []
            for row in rows:
                errors = []
                if row["visit_id"] not in visit_ids:
                    errors.append(f"missing visit_id={row['visit_id']}")
                if row["note_type_id"] not in note_type_ids:
                    errors.append(f"missing note_type_id={row['note_type_id']}")
                if row["author_id"] not in user_ids:
                    errors.append(f"missing author_id={row['author_id']}")
                if errors:
                    self.dlq.log(
                        source_forms_table("clinical_notes"),
                        row["note_id"],
                        "referential_integrity_error",
                        "; ".join(errors),
                        row,
                    )
                    skipped_total += 1
                    self.last_note_id = max(self.last_note_id, row["note_id"])
                    continue

                payload.append(
                    (
                        row["note_id"],
                        row["visit_id"],
                        row["note_type_id"],
                        clean_text(row["note_text"]) or "",
                        sanitize_datetime(row["recorded_at"]),
                        row["author_id"],
                    )
                )
                self.last_note_id = max(self.last_note_id, row["note_id"])

            sql = f"""
                INSERT INTO {target_table('clinicalnotes')} (
                    note_id, visit_id, note_type_id, note_text, recorded_at, author_id
                )
                VALUES %s
                ON CONFLICT (note_id) DO UPDATE SET
                    visit_id = EXCLUDED.visit_id,
                    note_type_id = EXCLUDED.note_type_id,
                    note_text = EXCLUDED.note_text,
                    recorded_at = EXCLUDED.recorded_at,
                    author_id = EXCLUDED.author_id
            """
            inserted_total += execute_values_batch(self.pg_conn, sql, payload)
            self._save_state()
            print(f"[progress] last_note_id={self.last_note_id} inserted_total={inserted_total} skipped_total={skipped_total}")

        print(f"clinicalnotes: {inserted_total} inserted, {skipped_total} skipped to DLQ")


if __name__ == "__main__":
    migrator = ClinicalNotesMigrator()
    try:
        migrator.run()
    finally:
        migrator.close()
