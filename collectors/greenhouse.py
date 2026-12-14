import html, re
from datetime import datetime
from collectors.base_collector import BaseCollector
from backend.utils import normalizer as n
from backend.utils.url_validator import is_http_url

def _clean(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(h or ""))).strip()

class GreenhouseCollector(BaseCollector):
    name = "greenhouse"
    def collect(self, board):
        data = self.get_json(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs", {"content": "true"})
        return [self.parse(j, board) for j in (data or {}).get("jobs", [])]

    def parse(self, j, board):
        loc = (j.get("location") or {}).get("name") or ""
        desc = _clean(j.get("content"))
        url = j.get("absolute_url")
        lo, hi = n.experience_range(desc)
        posted = j.get("first_published") or j.get("updated_at")
        return {
            "source": self.name, "source_job_id": str(j["id"]), "board": board,
            "title": (j.get("title") or "").strip(), "location_raw": loc,
            "country": n.country_from(loc), "work_mode": n.work_mode(loc, desc),
            "job_type": n.classify_type(j.get("title") or ""), "description": desc,
            "source_url": url if is_http_url(url) else None,
            "apply_url": url if is_http_url(url) else None,
            "experience_min": lo, "experience_max": hi,
            "original_posted_at": datetime.fromisoformat(posted) if posted else None,
            "raw": j,
        }
