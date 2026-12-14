# InternScout (temporary name, change APP_NAME in .env)
Job and internship finder. No login.
## Setup
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your Neon pooled DATABASE_URL
python -m backend.database.migrate
python -m workers.collect_jobs
python app.py          # http://127.0.0.1:5000
## Test
python -m pytest -q
## Add a source
Write a class in collectors/ with collect(board), register it in collectors/source_manager.py, add a row to workers/boards.json.
## Deploy
Site: Vercel (vercel.json). Database: Neon. Collection: GitHub Actions (.github/workflows/collect.yml). Add DATABASE_URL as a repo secret and a Vercel env var.
