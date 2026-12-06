"""Database Access Layer (DAL) using PyMySQL with parameterized queries."""

from contextlib import contextmanager
import os
from typing import Any, Dict, Generator, Iterable, List, Optional, Tuple, Union

from flask import Flask, current_app, g, has_app_context
import pymysql
from pymysql.connections import Connection
from pymysql.cursors import DictCursor

ParamsType = Optional[Union[Tuple[Any, ...], List[Any], Dict[str, Any]]]


def _db_settings() -> Dict[str, Any]:
    """Read MySQL connection settings from Flask config or environment variables."""
    if has_app_context():
        cfg = current_app.config
        return {
            "host": cfg.get("MYSQL_HOST", "127.0.0.1"),
            "port": int(cfg.get("MYSQL_PORT", 3306)),
            "user": cfg.get("MYSQL_USER", "root"),
            "password": cfg.get("MYSQL_PASSWORD", ""),
            "database": cfg.get("MYSQL_DB", "medicine_finder"),
        }
    return {
        "host": os.environ.get("MYSQL_HOST", "127.0.0.1"),
        "port": int(os.environ.get("MYSQL_PORT", "3306")),
        "user": os.environ.get("MYSQL_USER", "root"),
        "password": os.environ.get("MYSQL_PASSWORD", ""),
        "database": os.environ.get("MYSQL_DB", "medicine_finder"),
    }


def create_connection(database: Optional[str] = None) -> Connection:
    """Create a standalone PyMySQL connection using DictCursor."""
    settings = _db_settings()
    target_db = settings["database"] if database is None else database
    return pymysql.connect(
        host=settings["host"],
        port=settings["port"],
        user=settings["user"],
        password=settings["password"],
        database=target_db or None,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )


def get_db() -> Connection:
    """Get or create a request-scoped MySQL connection stored in Flask g."""
    if has_app_context():
        conn = getattr(g, "_mysql_conn", None)
        if conn is None or not conn.open:
            conn = create_connection()
            g._mysql_conn = conn
        return conn
    return create_connection()


def close_db(_error: Optional[BaseException] = None) -> None:
    """Close the request-scoped MySQL connection on application teardown."""
    conn = getattr(g, "_mysql_conn", None) if has_app_context() else None
    if conn is not None and conn.open:
        conn.close()
        g._mysql_conn = None


def init_app(app: Flask) -> None:
    """Register database teardown hooks with the Flask application."""
    app.teardown_appcontext(close_db)


@contextmanager
def db_transaction() -> Generator[Connection, None, None]:
    """Provide a transactional scope that commits on success and rolls back on error."""
    conn = get_db()
    manage_locally = not has_app_context()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        if manage_locally and conn.open:
            conn.close()


def query_all(sql: str, params: ParamsType = None) -> List[Dict[str, Any]]:
    """Execute a parameterized SELECT query and return all rows as dicts."""
    conn = get_db()
    manage_locally = not has_app_context()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, params or ())
            return list(cursor.fetchall())
    finally:
        if manage_locally and conn.open:
            conn.close()


def query_one(sql: str, params: ParamsType = None) -> Optional[Dict[str, Any]]:
    """Execute a parameterized SELECT query and return a single row or None."""
    conn = get_db()
    manage_locally = not has_app_context()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, params or ())
            return cursor.fetchone()
    finally:
        if manage_locally and conn.open:
            conn.close()


def execute_query(sql: str, params: ParamsType = None) -> Tuple[int, int]:
    """Execute a parameterized INSERT/UPDATE/DELETE statement.

    Returns:
        Tuple of (rowcount, lastrowid).
    """
    with db_transaction() as conn:
        with conn.cursor() as cursor:
            rowcount = cursor.execute(sql, params or ())
            return rowcount, cursor.lastrowid


def execute_many(sql: str, param_rows: Iterable[Union[Tuple[Any, ...], Dict[str, Any]]]) -> int:
    """Execute a parameterized statement for multiple parameter sets in one transaction."""
    with db_transaction() as conn:
        with conn.cursor() as cursor:
            return cursor.executemany(sql, list(param_rows))
