import time, requests

class BaseCollector:
    name = "base"
    def get_json(self, url, params=None, retries=3):
        for i in range(retries):
            try:
                r = requests.get(url, params=params, timeout=15, headers={"User-Agent": "InternScout/0.1"})
                if r.status_code == 429 or r.status_code >= 500:
                    time.sleep(2 ** i); continue
                r.raise_for_status()
                return r.json()
            except requests.RequestException:
                if i == retries - 1: raise
                time.sleep(2 ** i)
    def collect(self, board):
        """Return list of normalized job dicts. Must be implemented."""
        raise NotImplementedError
