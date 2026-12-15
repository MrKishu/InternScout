
ALTER TABLE jobs
ADD COLUMN IF NOT EXISTS last_seen_at TIMESTAMPTZ;

UPDATE jobs
SET last_seen_at = COALESCE(last_checked_at, created_at, now())
WHERE last_seen_at IS NULL;

CREATE INDEX IF NOT EXISTS jobs_last_seen_idx
ON jobs(company_id, last_seen_at);
