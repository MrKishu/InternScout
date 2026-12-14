import json, os, logging, pathlib, psycopg
from psycopg.types.json import Jsonb
from collectors.source_manager import REGISTRY
from backend.utils.normalizer import dedupe_key
log = logging.getLogger("collect")

def upsert(conn, company_id, name, j):
    key = dedupe_key(name, j["title"], j["location_raw"])
    row = conn.execute("""INSERT INTO jobs (company_id,title,job_type,country,location_raw,work_mode,description,
        source,source_job_id,source_url,apply_url,experience_min,experience_max,original_posted_at,status,dedupe_key)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'verified',%s)
        ON CONFLICT (source, source_job_id) DO UPDATE SET last_checked_at=now(), updated_at=now(),
          title=EXCLUDED.title, description=EXCLUDED.description, apply_url=EXCLUDED.apply_url
        RETURNING id, (xmax = 0) AS inserted""",
        (company_id, j["title"], j["job_type"], j["country"], j["location_raw"], j["work_mode"], j["description"],
         j["source"], j["source_job_id"], j["source_url"], j["apply_url"], j["experience_min"],
         j["experience_max"], j["original_posted_at"], key)).fetchone()
    conn.execute("INSERT INTO source_job_records (job_id,source,source_job_id,raw) VALUES (%s,%s,%s,%s)",
                 (row[0], j["source"], j["source_job_id"], Jsonb(j["raw"])))
    return row[1]

def run_board(url, cfg):
    stats = dict(fetched=0, new=0, updated=0, dup=0)
    with psycopg.connect(url) as conn:
        run_id = conn.execute("INSERT INTO collection_runs(source) VALUES (%s) RETURNING id", (cfg["source"],)).fetchone()[0]
        conn.commit()
        try:
            jobs = REGISTRY[cfg["source"]]().collect(cfg["board"])
            cid = conn.execute("""INSERT INTO companies(name,ats,board_token) VALUES (%s,%s,%s)
                ON CONFLICT (ats,board_token) DO UPDATE SET name=EXCLUDED.name RETURNING id""",
                (cfg["name"], cfg["source"], cfg["board"])).fetchone()[0]
            stats["fetched"] = len(jobs)
            for j in jobs:
                if not j["title"] or not j["apply_url"]: continue
                try:
                    with conn.transaction():
                        inserted = upsert(conn, cid, cfg["name"], j)
                    stats["new" if inserted else "updated"] += 1
                except psycopg.errors.UniqueViolation:
                    stats["dup"] += 1   # same company+title+location from another posting
            conn.execute("UPDATE collection_runs SET finished_at=now(),ok=true,fetched=%s,new_jobs=%s,updated_jobs=%s,duplicates=%s WHERE id=%s",
                         (stats["fetched"], stats["new"], stats["updated"], stats["dup"], run_id))
        except Exception as e:
            conn.rollback()
            log.exception("board failed: %s", cfg)
            conn.execute("UPDATE collection_runs SET finished_at=now(),ok=false,error=%s WHERE id=%s", (str(e)[:500], run_id))
        conn.commit()
    return stats

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    url = os.environ["DATABASE_URL"]
    for cfg in json.loads(pathlib.Path(__file__).with_name("boards.json").read_text()):
        print(cfg["name"], run_board(url, cfg))   # one failure never stops the rest
