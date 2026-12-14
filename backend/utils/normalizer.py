import re, hashlib

def classify_type(title, desc=""):
    t = title.lower()
    if re.search(r"\bintern(ship)?\b|\btrainee\b", t): return "internship"
    if re.search(r"\bgraduate\b|\bnew grad\b", t): return "graduate"
    if re.search(r"\bfresher\b", t): return "fresher"
    if re.search(r"\bjunior\b|\bentry[- ]level\b|\bassociate\b", t): return "entry_level"
    return "other"

def work_mode(location, desc=""):
    s = f"{location} {desc[:500]}".lower()
    if "hybrid" in s: return "hybrid"
    if "remote" in s: return "remote"
    return "not_specified"

COUNTRIES = {"india": "India", "united states": "USA", "usa": "USA", "united kingdom": "UK",
             "uk": "UK", "canada": "Canada", "germany": "Germany", "australia": "Australia"}

def country_from(location):
    low = (location or "").lower()
    for k, v in COUNTRIES.items():
        if re.search(rf"\b{re.escape(k)}\b", low): return v
    return None

def experience_range(text):
    """Only returns a value when the text clearly states years."""
    m = re.search(r"(\d+)\s*(?:-|to|–)\s*(\d+)\s*years", text.lower())
    if m: return int(m[1]), int(m[2])
    return None, None

def dedupe_key(company, title, location):
    norm = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
    return hashlib.sha256(f"{norm(company)}|{norm(title)}|{norm(location)}".encode()).hexdigest()
