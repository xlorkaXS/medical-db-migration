from __future__ import annotations

from common import execute_values_batch, get_mysql_connection, get_pg_connection
from migration_context import source_core_table, source_users_table, target_table


class ReferenceMigrator:
    def __init__(self):
        self.mysql_conn = get_mysql_connection()
        self.pg_conn = get_pg_connection()

    def close(self):
        self.mysql_conn.close()
        self.pg_conn.close()

    def fetch_mysql_rows(self, sql: str):
        with self.mysql_conn.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()

    def migrate_roles(self):
        rows = self.fetch_mysql_rows(f"SELECT role_id, role_name FROM {source_users_table('roles')} ORDER BY role_id")
        payload = [(row["role_id"], row["role_name"]) for row in rows]
        sql = f"""
            INSERT INTO {target_table('roles')} (role_id, role_name)
            VALUES %s
            ON CONFLICT (role_id) DO UPDATE SET role_name = EXCLUDED.role_name
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"roles: {len(payload)}")

    def migrate_specializations(self):
        rows = self.fetch_mysql_rows(
            f"SELECT specialization_id, name FROM {source_users_table('specializations')} ORDER BY specialization_id"
        )
        payload = [(row["specialization_id"], row["name"]) for row in rows]
        sql = f"""
            INSERT INTO {target_table('specializations')} (specialization_id, name)
            VALUES %s
            ON CONFLICT (specialization_id) DO UPDATE SET name = EXCLUDED.name
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"specializations: {len(payload)}")

    def migrate_departments(self):
        rows = self.fetch_mysql_rows(
            f"SELECT department_id, name, profile FROM {source_core_table('departments')} ORDER BY department_id"
        )
        payload = [(row["department_id"], row["name"], row["profile"]) for row in rows]
        sql = f"""
            INSERT INTO {target_table('departments')} (department_id, name, profile)
            VALUES %s
            ON CONFLICT (department_id) DO UPDATE SET
                name = EXCLUDED.name,
                profile = EXCLUDED.profile
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"departments: {len(payload)}")

    def migrate_users(self):
        rows = self.fetch_mysql_rows(
            f"""
            SELECT user_id, login, password_hash, last_name, first_name, second_name, role_id, specialization_id, is_active
            FROM {source_users_table('users')}
            ORDER BY user_id
            """
        )
        payload = [
            (
                row["user_id"],
                row["login"],
                row["password_hash"],
                row["last_name"],
                row["first_name"],
                row["second_name"],
                row["role_id"],
                row["specialization_id"],
                bool(row["is_active"]),
            )
            for row in rows
        ]
        sql = f"""
            INSERT INTO {target_table('users')} (
                user_id, login, password_hash, last_name, first_name, second_name, role_id, specialization_id, is_active
            )
            VALUES %s
            ON CONFLICT (user_id) DO UPDATE SET
                login = EXCLUDED.login,
                password_hash = EXCLUDED.password_hash,
                last_name = EXCLUDED.last_name,
                first_name = EXCLUDED.first_name,
                second_name = EXCLUDED.second_name,
                role_id = EXCLUDED.role_id,
                specialization_id = EXCLUDED.specialization_id,
                is_active = EXCLUDED.is_active
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"users: {len(payload)}")

    def migrate_note_types(self):
        rows = self.fetch_mysql_rows(
            f"SELECT note_type_id, name FROM {source_core_table('note_types')} ORDER BY note_type_id"
        )
        payload = [(row["note_type_id"], row["name"]) for row in rows]
        sql = f"""
            INSERT INTO {target_table('clinicalnotetypes')} (note_type_id, name)
            VALUES %s
            ON CONFLICT (note_type_id) DO UPDATE SET name = EXCLUDED.name
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"clinicalnotetypes: {len(payload)}")

    def migrate_mkb10_codes(self):
        rows = self.fetch_mysql_rows(
            f"SELECT code, description FROM {source_core_table('mkb10_codes')} ORDER BY code"
        )
        payload = [(row["code"], row["description"]) for row in rows]
        sql = f"""
            INSERT INTO {target_table('mkb10_codes')} (code, description)
            VALUES %s
            ON CONFLICT (code) DO UPDATE SET description = EXCLUDED.description
        """
        execute_values_batch(self.pg_conn, sql, payload)
        print(f"mkb10_codes: {len(payload)}")

    def run(self):
        self.migrate_roles()
        self.migrate_specializations()
        self.migrate_departments()
        self.migrate_users()
        self.migrate_note_types()
        self.migrate_mkb10_codes()


if __name__ == "__main__":
    migrator = ReferenceMigrator()
    try:
        migrator.run()
    finally:
        migrator.close()
