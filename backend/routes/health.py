from flask import Blueprint, jsonify
from backend.database import connection

bp = Blueprint("health", __name__)


@bp.get("/api/health")
def health():
    db = connection.check_db()
    ok = db in ("up", "not_configured")
    body = {"status": "ok" if ok else "degraded", "database": db}
    return jsonify(body), 200 if ok else 503
