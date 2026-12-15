from flask import Blueprint, jsonify, request
from backend.database import connection as db

bp = Blueprint("jobs", __name__)
SORTS = {"newest": "j.original_posted_at DESC NULLS LAST", "oldest": "j.original_posted_at ASC NULLS LAST",
         "closing": "j.deadline ASC NULLS LAST", "company": "c.name ASC"}
TYPES = {"internship", "fresher", "entry_level", "graduate"}
MODES = {"remote", "hybrid", "onsite", "not_specified"}
COLS = """j.id,j.title,c.name AS company,j.job_type,j.country,j.location_raw,j.work_mode,j.remote_eligibility,
  j.experience_min,j.experience_max,j.original_posted_at,j.apply_url,j.source,j.last_checked_at,
  j.salary_min::float AS salary_min,j.salary_max::float AS salary_max,j.currency,j.education,j.deadline,
  left(j.description, 280) AS summary, (length(j.description) > 280) AS summary_truncated"""

@bp.get("/api/jobs")
def list_jobs():
    a = request.args
    where, p = ["j.status='verified'"], []
    if a.get("q"):
        where.append("(j.title ILIKE %s OR c.name ILIKE %s)"); p += [f"%{a['q'][:80]}%"] * 2
    if a.get("country"): where.append("j.country=%s"); p.append(a["country"][:40])
    if a.get("job_type") in TYPES: where.append("j.job_type=%s"); p.append(a["job_type"])
    if a.get("work_mode") in MODES: where.append("j.work_mode=%s"); p.append(a["work_mode"])
    try:
        page = max(1, int(a.get("page", 1))); size = min(50, max(1, int(a.get("size", 20))))
    except ValueError:
        return jsonify({"error": "Invalid page or size"}), 400
    order = SORTS.get(a.get("sort", "newest"))
    if not order: return jsonify({"error": "Invalid sort"}), 400
    w = " AND ".join(where)
    base = f"FROM jobs j JOIN companies c ON c.id=j.company_id WHERE {w}"
    total = db.fetch_all(f"SELECT count(*) AS n {base}", p)[0]["n"]
    rows = db.fetch_all(f"SELECT {COLS} {base} ORDER BY {order} LIMIT %s OFFSET %s", p + [size, (page - 1) * size])
    return jsonify({"total": total, "page": page, "size": size, "jobs": rows})

@bp.get("/api/jobs/<int:job_id>")
def job_detail(job_id):
    rows = db.fetch_all(f"SELECT {COLS}, j.description, j.education, j.source_url, j.deadline FROM jobs j JOIN companies c ON c.id=j.company_id WHERE j.id=%s AND j.status='verified'", [job_id])
    return (jsonify(rows[0]), 200) if rows else (jsonify({"error": "Not found"}), 404)
