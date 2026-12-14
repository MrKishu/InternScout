import logging
from psycopg_pool import ConnectionPool

log = logging.getLogger(__name__)
_pool = None


def init_pool(database_url, max_size=3):
    """Create the pool once. Does not connect until first use."""
    global _pool
    if not database_url:
        return None
    if _pool is None:
        _pool = ConnectionPool(
            database_url, min_size=0, max_size=max_size,
            open=False, timeout=5,
        )
        _pool.open(wait=False)
    return _pool


def check_db(database_url=None):
    """Return 'up', 'down', or 'not_configured'. Never raises."""
    if _pool is None:
        return "not_configured"
    try:
        with _pool.connection(timeout=5) as conn:
            conn.execute("SELECT 1")
        return "up"
    except Exception:
        log.exception("Database health check failed")
        return "down"


def fetch_all(sql, params=()):
    from psycopg.rows import dict_row
    with _pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            return cur.fetchall()
