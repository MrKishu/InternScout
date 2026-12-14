CREATE TABLE IF NOT EXISTS companies (
  id SERIAL PRIMARY KEY, name TEXT NOT NULL, domain TEXT, country TEXT,
  career_url TEXT, ats TEXT, board_token TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (ats, board_token));
CREATE TABLE IF NOT EXISTS jobs (
  id BIGSERIAL PRIMARY KEY,
  company_id INT NOT NULL REFERENCES companies(id),
  title TEXT NOT NULL,
  job_type TEXT NOT NULL DEFAULT 'other' CHECK (job_type IN ('internship','fresher','entry_level','graduate','other')),
  category TEXT, country TEXT, city TEXT, location_raw TEXT,
  work_mode TEXT NOT NULL DEFAULT 'not_specified' CHECK (work_mode IN ('remote','hybrid','onsite','not_specified')),
  remote_eligibility TEXT NOT NULL DEFAULT 'unknown' CHECK (remote_eligibility IN ('worldwide','india','selected_countries','work_auth_required','unknown')),
  description TEXT, ai_summary TEXT,
  source TEXT NOT NULL, source_job_id TEXT NOT NULL, source_url TEXT, apply_url TEXT,
  salary_min NUMERIC, salary_max NUMERIC, currency TEXT,
  experience_min INT, experience_max INT, education TEXT,
  deadline TIMESTAMPTZ, original_posted_at TIMESTAMPTZ,
  last_checked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  status TEXT NOT NULL DEFAULT 'needs_review' CHECK (status IN ('verified','needs_review','suspicious','expired','duplicate','broken_link','rejected')),
  status_reason TEXT, dedupe_key TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (source, source_job_id));
CREATE UNIQUE INDEX IF NOT EXISTS jobs_dedupe_uq ON jobs(dedupe_key);
CREATE INDEX IF NOT EXISTS jobs_public_idx ON jobs(original_posted_at DESC) WHERE status='verified';
CREATE INDEX IF NOT EXISTS jobs_filter_idx ON jobs(country, job_type, work_mode);
CREATE TABLE IF NOT EXISTS source_job_records (
  id BIGSERIAL PRIMARY KEY, job_id BIGINT REFERENCES jobs(id) ON DELETE CASCADE,
  source TEXT NOT NULL, source_job_id TEXT NOT NULL, raw JSONB NOT NULL,
  fetched_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS collection_runs (
  id BIGSERIAL PRIMARY KEY, source TEXT NOT NULL, started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at TIMESTAMPTZ, ok BOOLEAN, fetched INT DEFAULT 0, new_jobs INT DEFAULT 0,
  updated_jobs INT DEFAULT 0, duplicates INT DEFAULT 0, error TEXT);
CREATE TABLE IF NOT EXISTS reported_jobs (
  id BIGSERIAL PRIMARY KEY, job_id BIGINT REFERENCES jobs(id) ON DELETE CASCADE,
  reason TEXT NOT NULL, note TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now());
