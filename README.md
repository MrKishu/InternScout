# InternScout

A job and internship listing platform that collects openings from company career boards into one place.

**Live site:** https://internscout-live.vercel.app/

![InternScout home page](screenshot.png)

## Why I built it
Students often have to check many career pages to find openings. InternScout brings them together.

## Features
- 700+ job listings from company career boards
- Search, filters, sorting and pagination
- Direct application links
- Job collection every 24 hours with GitHub Actions

## Tech stack
- **Backend:** Python, Flask
- **Database:** Neon PostgreSQL
- **Frontend:** JavaScript, [HTML, CSS]
- **Automation:** GitHub Actions
- **Hosting:** Vercel

## How it works
1. A scheduled GitHub Actions workflow runs a Python script.
2. The script fetches jobs from career board APIs.
3. The data is saved in PostgreSQL.
4. The Flask app reads it and shows it on the website.

## Run it locally

```bash
git clone [your repo URL]
cd [folder name]
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file:

```
DATABASE_URL=[your PostgreSQL connection string]
```

Start the app:

```bash
python [app.py]
```

## Author
Kishan N K
[GitHub](https://github.com/MrKishu) | [LinkedIn](https://www.linkedin.com/in/kishan-nk/)
