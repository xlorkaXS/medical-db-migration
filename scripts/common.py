from __future__ import annotations

import csv
import datetime as dt
import json
import os
from pathlib import Path
from typing import Iterable

import psycopg2
import pymysql
from psycopg2.extras import execute_values

from config import MYSQL_CONFIG, PG_CONFIG
from project_paths import ensure_parent_dir


CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "100"))


def get_mysql_connection():
    return pymysql.connect(**MYSQL_CONFIG)


def get_pg_connection():
    return psycopg2.connect(**PG_CONFIG)


def clean_text(value):
    if value is None:
        return None
    cleaned = str(value).replace("\x00", "").strip()
    return cleaned if cleaned else None


def sanitize_date(value):
    if value is None:
        return dt.date(1900, 1, 1)
    if isinstance(value, dt.datetime):
        value = value.date()
    if isinstance(value, dt.date):
        return value if value.year >= 1900 else dt.date(1900, 1, 1)
    text_value = clean_text(value)
    if text_value is None or text_value.startswith("0000"):
        return dt.date(1900, 1, 1)
    try:
        return dt.date.fromisoformat(text_value)
    except ValueError:
        return dt.date(1900, 1, 1)


def sanitize_datetime(value):
    if value is None:
        return dt.datetime(1900, 1, 1)
    if isinstance(value, dt.datetime):
        return value
    if isinstance(value, dt.date):
        return dt.datetime.combine(value, dt.time.min)
    text_value = clean_text(value)
    if text_value is None or text_value.startswith("0000"):
        return dt.datetime(1900, 1, 1)
    try:
        return dt.datetime.fromisoformat(text_value)
    except ValueError:
        return dt.datetime(1900, 1, 1)


def execute_values_batch(pg_conn, sql: str, rows: list[tuple], page_size: int = CHUNK_SIZE) -> int:
    if not rows:
        return 0
    with pg_conn.cursor() as cursor:
        execute_values(cursor, sql, rows, page_size=page_size)
    pg_conn.commit()
    return len(rows)


class DLQLogger:
    def __init__(self, file_path: Path):
        self.file_path = ensure_parent_dir(file_path)
        file_exists = self.file_path.exists()
        self.handle = open(self.file_path, mode="a", encoding="utf-8", newline="")
        self.writer = csv.writer(self.handle)
        if not file_exists:
            self.writer.writerow(["source_table", "record_id", "error_type", "error_message", "raw_data"])
            self.handle.flush()

    def log(self, source_table_name: str, record_id, error_type: str, error_message: str, raw_data) -> None:
        payload = raw_data
        if not isinstance(payload, str):
            payload = json.dumps(payload, ensure_ascii=False, default=str)
        self.writer.writerow([source_table_name, record_id, error_type, error_message, payload])
        self.handle.flush()

    def close(self) -> None:
        self.handle.flush()
        self.handle.close()


def write_csv_report(path: Path, fieldnames: Iterable[str], rows: Iterable[dict]) -> None:
    target = ensure_parent_dir(path)
    with open(target, mode="w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fieldnames))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
