
import hashlib
import json
import logging
import sys

from dotenv import load_dotenv

load_dotenv()

from config import Config
from collectors.source_manager import REGISTRY
from backend.database.connection import init_pool, get_connection
from backend.utils.url_validator import is_http_url


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

log = logging.getLogger("InternScout")

SOURCE = "greenhouse"
EXPIRY_GRACE_HOURS = 48

VALID_JOB_TYPES = {
    "internship",
    "fresher",
    "entry_level",
    "graduate",
    "other",
}

VALID_WORK_MODES = {
    "remote",
    "hybrid",
    "onsite",
    "not_specified",
}


def make_dedupe_key(company_id, source, source_job_id):
    value = f"{company_id}|{source}|{source_job_id}"
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def get_company_id(cursor, board):
    cursor.execute(
        """
        INSERT INTO companies (name, ats, board_token)
        VALUES (%s, %s, %s)
        ON CONFLICT (ats, board_token)
        DO UPDATE SET name = EXCLUDED.name
        RETURNING id
        """,
        (board["name"], board["source"], board["board"])
    )

    return cursor.fetchone()[0]


def save_raw_record(cursor, job_id, job):
    cursor.execute(
        """
        INSERT INTO source_job_records (
            job_id,
            source,
            source_job_id,
            raw
        )
        VALUES (%s, %s, %s, %s::jsonb)
        ON CONFLICT (job_id, source, source_job_id)
        DO UPDATE SET
            raw = EXCLUDED.raw,
            fetched_at = now()
        """,
        (
            job_id,
            SOURCE,
            str(job["source_job_id"]),
            json.dumps(job.get("raw") or {}, default=str)
        )
    )


def save_job(cursor, company_id, job):
    title = (job.get("title") or "").strip()
    source_job_id = str(job.get("source_job_id") or "").strip()

    if not title or not source_job_id:
        raise ValueError("Missing job title or source job ID")

    job_type = job.get("job_type") or "other"

    if job_type not in VALID_JOB_TYPES:
        job_type = "other"

    work_mode = job.get("work_mode") or "not_specified"

    if work_mode not in VALID_WORK_MODES:
        work_mode = "not_specified"

    source_url = job.get("source_url")
    apply_url = job.get("apply_url")

    if not is_http_url(source_url):
        source_url = None

    if not is_http_url(apply_url):
        apply_url = None

    dedupe_key = make_dedupe_key(
        company_id,
        SOURCE,
        source_job_id
    )

    posted_at = job.get("original_posted_at")

    # Check for an existing job from this source.
    cursor.execute(
        """
        SELECT id
        FROM jobs
        WHERE source = %s
          AND source_job_id = %s
        """,
        (SOURCE, source_job_id)
    )

    existing = cursor.fetchone()

    if existing:
        job_id = existing[0]

        cursor.execute(
            """
            UPDATE jobs
            SET
                title = %s,
                job_type = %s,
                country = %s,
                location_raw = %s,
                work_mode = %s,
                description = %s,
                source_url = %s,
                apply_url = %s,
                experience_min = %s,
                experience_max = %s,
                original_posted_at =
                    COALESCE(%s, original_posted_at),
                last_checked_at = now(),
                last_seen_at = now(),
                updated_at = now(),
                status = CASE
                    WHEN status = 'expired' THEN 'verified'
                    ELSE status
                END,
                status_reason = CASE
                    WHEN status = 'expired' THEN
                        'Job appeared again on the official source'
                    ELSE status_reason
                END
            WHERE id = %s
            """,
            (
                title,
                job_type,
                job.get("country"),
                job.get("location_raw"),
                work_mode,
                job.get("description"),
                source_url,
                apply_url,
                job.get("experience_min"),
                job.get("experience_max"),
                posted_at,
                job_id
            )
        )

        save_raw_record(cursor, job_id, job)

        return "updated"

    # Check whether another job already uses this dedupe key.
    cursor.execute(
        """
        SELECT id
        FROM jobs
        WHERE dedupe_key = %s
        """,
        (dedupe_key,)
    )

    duplicate = cursor.fetchone()

    if duplicate:
        return "duplicate"

    # Insert a new job.
    cursor.execute(
        """
        INSERT INTO jobs (
            company_id,
            title,
            job_type,
            country,
            location_raw,
            work_mode,
            description,
            source,
            source_job_id,
            source_url,
            apply_url,
            experience_min,
            experience_max,
            original_posted_at,
            last_checked_at,
            last_seen_at,
            status,
            status_reason,
            dedupe_key
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s,
            now(), now(),
            'verified',
            'Fetched from official Greenhouse job board',
            %s
        )
        RETURNING id
        """,
        (
            company_id,
            title,
            job_type,
            job.get("country"),
            job.get("location_raw"),
            work_mode,
            job.get("description"),
            SOURCE,
            source_job_id,
            source_url,
            apply_url,
            job.get("experience_min"),
            job.get("experience_max"),
            posted_at,
            dedupe_key
        )
    )

    job_id = cursor.fetchone()[0]

    save_raw_record(cursor, job_id, job)

    return "new"


def create_collection_run(cursor, board):
    cursor.execute(
        """
        INSERT INTO collection_runs (source)
        VALUES (%s)
        RETURNING id
        """,
        (f'{board["source"]}:{board["board"]}',)
    )

    return cursor.fetchone()[0]


def update_collection_run(cursor, run_id, stats, success, error=None):
    cursor.execute(
        """
        UPDATE collection_runs
        SET
            finished_at = now(),
            ok = %s,
            fetched = %s,
            new_jobs = %s,
            updated_jobs = %s,
            duplicates = %s,
            error = %s
        WHERE id = %s
        """,
        (
            success,
            stats["fetched"],
            stats["new"],
            stats["updated"],
            stats["duplicates"],
            error[:2000] if error else None,
            run_id
        )
    )


def run_board(board):
    conn = get_connection()
    cursor = conn.cursor()

    run_id = None

    stats = {
        "board": board["name"],
        "fetched": 0,
        "new": 0,
        "updated": 0,
        "duplicates": 0,
        "failed": 0,
        "expired": 0
    }

    try:
        run_id = create_collection_run(cursor, board)
        conn.commit()

        log.info("Fetching jobs from %s", board["name"])

        collector = REGISTRY[board["source"]]()
        jobs = collector.collect(board["board"])

        if not isinstance(jobs, list):
            raise ValueError("Collector returned an invalid response")

        if not jobs:
            raise ValueError(
                "Empty job response. Collection stopped to prevent "
                "incorrect job expiry."
            )

        stats["fetched"] = len(jobs)

        company_id = get_company_id(cursor, board)
        conn.commit()

        # Process jobs in batches.
        processed = 0

        for job in jobs:
            cursor.execute("SAVEPOINT job_savepoint")

            try:
                action = save_job(cursor, company_id, job)

                cursor.execute("RELEASE SAVEPOINT job_savepoint")

                if action == "new":
                    stats["new"] += 1
                elif action == "updated":
                    stats["updated"] += 1
                else:
                    stats["duplicates"] += 1

            except Exception:
                cursor.execute(
                    "ROLLBACK TO SAVEPOINT job_savepoint"
                )
                cursor.execute(
                    "RELEASE SAVEPOINT job_savepoint"
                )

                stats["failed"] += 1

                log.exception(
                    "Failed to save job: %s",
                    job.get("title", "Unknown")
                )

            processed += 1

            if processed % 50 == 0:
                conn.commit()

                log.info(
                    "Processed %s/%s jobs for %s",
                    processed,
                    len(jobs),
                    board["name"]
                )

        # Commit remaining jobs.
        conn.commit()

        # Expire old jobs only if every fetched job was processed.
        if stats["failed"] == 0:
            cursor.execute(
                """
                UPDATE jobs
                SET
                    status = 'expired',
                    status_reason =
                        'Not seen in a successful recent collection',
                    updated_at = now()
                WHERE company_id = %s
                  AND source = %s
                  AND status IN ('verified', 'needs_review')
                  AND last_seen_at <
                      now() - (%s * interval '1 hour')
                """,
                (
                    company_id,
                    SOURCE,
                    EXPIRY_GRACE_HOURS
                )
            )

            stats["expired"] = cursor.rowcount
            conn.commit()

        else:
            log.warning(
                "Expiry skipped for %s because some jobs failed",
                board["name"]
            )

        success = stats["failed"] == 0

        error = (
            f'{stats["failed"]} job(s) failed'
            if stats["failed"]
            else None
        )

        update_collection_run(
            cursor,
            run_id,
            stats,
            success,
            error
        )

        conn.commit()

        log.info(
            "Completed %s | fetched=%s new=%s updated=%s "
            "duplicates=%s failed=%s expired=%s",
            board["name"],
            stats["fetched"],
            stats["new"],
            stats["updated"],
            stats["duplicates"],
            stats["failed"],
            stats["expired"]
        )

        return success

    except Exception as exc:
        conn.rollback()

        log.exception(
            "Collection failed for %s",
            board["name"]
        )

        if run_id is not None:
            try:
                update_collection_run(
                    cursor,
                    run_id,
                    stats,
                    False,
                    str(exc)
                )
                conn.commit()

            except Exception:
                conn.rollback()
                log.exception("Could not save collection failure")

        return False

    finally:
        cursor.close()
        conn.close()


def main():
    if not Config.DATABASE_URL:
        log.error("DATABASE_URL is missing")
        return 1

    init_pool(Config.DATABASE_URL)

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT id, name, ats, board_token
            FROM companies
            WHERE ats = %s
              AND board_token IS NOT NULL
            ORDER BY id
            """,
            (SOURCE,)
        )

        companies = cursor.fetchall()

    finally:
        cursor.close()
        conn.close()

    if not companies:
        log.error("No Greenhouse companies found")
        return 1

    all_successful = True

    for company_id, name, ats, board_token in companies:
        board = {
            "source": ats,
            "board": board_token,
            "name": name
        }

        log.info("Starting collection: %s", name)

        if not run_board(board):
            all_successful = False

    if not all_successful:
        log.error("One or more collection runs failed")
        return 1

    log.info("All collection runs completed successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
