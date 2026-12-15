import logging
import ssl
from urllib.parse import urlparse, unquote

import pg8000.dbapi

log = logging.getLogger(__name__)

_database_url = None
_pool = None

def init_pool(database_url, max_size=3):
    """
    Keep compatibility with the existing application and tests.
    """
    global _database_url, _pool
    _database_url = database_url
    _pool = database_url if database_url else None
    return _pool


def get_connection():
    if not _database_url:
        raise RuntimeError("DATABASE_URL is not configured")

    parsed = urlparse(_database_url)

    if parsed.scheme not in ("postgres", "postgresql"):
        raise ValueError("DATABASE_URL must be a PostgreSQL URL")

    return pg8000.dbapi.connect(
        user=unquote(parsed.username or ""),
        password=unquote(parsed.password or ""),
        host=parsed.hostname,
        port=parsed.port or 5432,
        database=unquote(parsed.path.lstrip("/")),
        ssl_context=ssl.create_default_context(),
        timeout=10,
    )


def check_db(database_url=None):
    """Return 'up', 'down', or 'not_configured'. Never raises."""
    if _pool is None:
        return "not_configured"

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        return "up"

    except Exception:
        log.exception("Database health check failed")
        return "down"

    finally:
        if conn is not None:
            conn.close()


def fetch_all(sql, params=()):
    """Execute a query and return rows as dictionaries."""
    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(sql, tuple(params))

        if cursor.description is None:
            return []

        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()

        return [
            dict(zip(columns, row))
            for row in rows
        ]

    finally:
        conn.close()