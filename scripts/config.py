from __future__ import annotations

import os

import pymysql.cursors


MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "33060")),
    "user": os.getenv("MYSQL_USER", ""),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "source_core"),
    "cursorclass": pymysql.cursors.DictCursor,
    "connect_timeout": int(os.getenv("MYSQL_CONNECT_TIMEOUT", "10")),
    "read_timeout": int(os.getenv("MYSQL_READ_TIMEOUT", "60")),
    "write_timeout": int(os.getenv("MYSQL_WRITE_TIMEOUT", "60")),
    "charset": "utf8mb4",
    "autocommit": True,
}

PG_CONFIG = {
    "host": os.getenv("PG_HOST", "127.0.0.1"),
    "port": int(os.getenv("PG_PORT", "54330")),
    "user": os.getenv("PG_USER", ""),
    "password": os.getenv("PG_PASSWORD", ""),
    "dbname": os.getenv("PG_DBNAME", "migration_demo"),
    "connect_timeout": int(os.getenv("PG_CONNECT_TIMEOUT", "10")),
}
