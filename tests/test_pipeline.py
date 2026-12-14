import pytest
from unittest.mock import patch
from backend.utils import normalizer as n
from backend.utils.url_validator import is_safe_url, is_http_url
from collectors.greenhouse import GreenhouseCollector
from app import create_app
from config import TestConfig

def test_job_types():
    assert n.classify_type("Software Engineering Intern") == "internship"
    assert n.classify_type("New Grad Engineer") == "graduate"
    assert n.classify_type("Staff Engineer") == "other"

def test_remote_is_not_worldwide_and_mode_detected():
    assert n.work_mode("Remote - US") == "remote"
    assert n.work_mode("Bengaluru") == "not_specified"

def test_experience_only_when_stated():
    assert n.experience_range("Need 0-2 years experience") == (0, 2)
    assert n.experience_range("great team") == (None, None)

def test_dedupe_key_ignores_case_and_punctuation():
    assert n.dedupe_key("Acme", "SWE Intern!", "Pune") == n.dedupe_key("acme", "swe  intern", "pune")

@pytest.mark.parametrize("u", ["http://localhost/x", "http://127.0.0.1", "http://169.254.169.254/latest",
                               "http://10.0.0.5", "file:///etc/passwd", "ftp://x.com", "not a url"])
def test_ssrf_blocked(u):
    assert not is_safe_url(u)

def test_http_url_check():
    assert is_http_url("https://a.com/x") and not is_http_url("javascript:alert(1)")

FIXTURE = {"jobs": [
  {"id": 1, "title": "Data Intern", "location": {"name": "Remote, India"}, "absolute_url": "https://x.com/1",
   "content": "&lt;p&gt;0-1 years&lt;/p&gt;", "first_published": "2026-01-02T10:00:00+00:00"},
  {"id": 2, "title": "Bad Link Job", "absolute_url": "javascript:alert(1)"}]}

def test_greenhouse_parse_and_missing_fields():
    with patch.object(GreenhouseCollector, "get_json", return_value=FIXTURE):
        jobs = GreenhouseCollector().collect("demo")
    assert jobs[0]["job_type"] == "internship" and jobs[0]["country"] == "India"
    assert jobs[0]["experience_max"] == 1
    assert jobs[1]["apply_url"] is None   # unsafe link dropped

def test_greenhouse_empty_response():
    with patch.object(GreenhouseCollector, "get_json", return_value=None):
        assert GreenhouseCollector().collect("demo") == []

def test_jobs_api_rejects_bad_input():
    c = create_app(TestConfig).test_client()
    assert c.get("/api/jobs?page=abc").status_code == 400
    assert c.get("/api/jobs?sort=DROP").status_code == 400
