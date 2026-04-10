from __future__ import annotations

import os


TARGET_SCHEMA = os.getenv("TARGET_SCHEMA", "public")
TECH_SCHEMA = os.getenv("TECH_SCHEMA", "tech")

SOURCE_CORE_SCHEMA = os.getenv("SOURCE_CORE_SCHEMA", "source_core")
SOURCE_USERS_SCHEMA = os.getenv("SOURCE_USERS_SCHEMA", "source_users")
SOURCE_FORMS_SCHEMA = os.getenv("SOURCE_FORMS_SCHEMA", "source_forms")


def source_table(schema_name: str, table_name: str) -> str:
    return f"`{schema_name}`.`{table_name}`"


def source_core_table(table_name: str) -> str:
    return source_table(SOURCE_CORE_SCHEMA, table_name)


def source_users_table(table_name: str) -> str:
    return source_table(SOURCE_USERS_SCHEMA, table_name)


def source_forms_table(table_name: str) -> str:
    return source_table(SOURCE_FORMS_SCHEMA, table_name)


def target_table(table_name: str) -> str:
    return f"{TARGET_SCHEMA}.{table_name}"


def tech_table(table_name: str) -> str:
    return f"{TECH_SCHEMA}.{table_name}"
