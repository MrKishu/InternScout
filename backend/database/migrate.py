import os
import glob
import ssl
import re
from urllib.parse import urlparse, unquote
from dotenv import load_dotenv
load_dotenv()

import pg8000.dbapi


def get_connection(url):
    parsed = urlparse(url)

    if parsed.scheme not in ("postgres", "postgresql"):
        raise ValueError("Invalid PostgreSQL DATABASE_URL")

    return pg8000.dbapi.connect(
        user=unquote(parsed.username or ""),
        password=unquote(parsed.password or ""),
        host=parsed.hostname,
        port=parsed.port or 5432,
        database=unquote(parsed.path.lstrip("/")),
        ssl_context=ssl.create_default_context(),
        timeout=10,
    )


def run(url):
    conn = get_connection(url)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                name TEXT PRIMARY KEY
            )
        """)

        cursor.execute("SELECT name FROM schema_migrations")
        done = {row[0] for row in cursor.fetchall()}

        migration_files = sorted(
            glob.glob(
                os.path.join(
                    os.path.dirname(__file__),
                    "../../migrations/*.sql"
                )
            )
        )

        for file_path in migration_files:
            name = os.path.basename(file_path)

            if name in done:
                print("already applied:", name)
                continue

            with open(file_path, "r", encoding="utf-8") as file:
                sql = file.read()

            # These migration files contain ordinary SQL statements.
            statements = [
                statement.strip()
                for statement in re.split(r";\s*(?:\n|$)", sql)
                if statement.strip()
            ]

            for statement in statements:
                cursor.execute(statement)

            cursor.execute(
                "INSERT INTO schema_migrations (name) VALUES (%s)",
                (name,)
            )

            conn.commit()
            print("applied:", name)

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    database_url = os.environ.get("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is missing")

    run(database_url)