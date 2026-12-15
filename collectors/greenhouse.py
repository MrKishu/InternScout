
import html
import re
from datetime import datetime

from collectors.base_collector import BaseCollector
from backend.utils import normalizer as n
from backend.utils.url_validator import is_http_url


def _clean(content):
    return re.sub(
        r"\s+",
        " ",
        re.sub(r"<[^>]+>", " ", html.unescape(content or ""))
    ).strip()


class GreenhouseCollector(BaseCollector):
    name = "greenhouse"

    def collect(self, board):
        url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs"

        data = self.get_json(url, {"content": "true"})

        if data is None:
            return []

        if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
            raise ValueError(
                f"Invalid Greenhouse response for board: {board}"
            )

        return [
            self.parse(job, board)
            for job in data["jobs"]
        ]

    def parse(self, job, board):
        location = (job.get("location") or {}).get("name") or ""
        description = _clean(job.get("content"))

        url = job.get("absolute_url")

        experience_min, experience_max = n.experience_range(description)

        posted = job.get("first_published") or job.get("updated_at")

        posted_at = None
        if posted:
            posted_at = datetime.fromisoformat(
                posted.replace("Z", "+00:00")
            )

        return {
            "source": self.name,
            "source_job_id": str(job["id"]),
            "board": board,
            "title": (job.get("title") or "").strip(),
            "location_raw": location,
            "country": n.country_from(location),
            "work_mode": n.work_mode(location, description),
            "job_type": n.classify_type(job.get("title") or ""),
            "description": description,
            "source_url": url if is_http_url(url) else None,
            "apply_url": url if is_http_url(url) else None,
            "experience_min": experience_min,
            "experience_max": experience_max,
            "original_posted_at": posted_at,
            "raw": job,
        }
