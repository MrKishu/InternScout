import os, glob, sys, psycopg

def run(url):
    with psycopg.connect(url) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(name TEXT PRIMARY KEY)")
        done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations")}
        for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "../../migrations/*.sql"))):
            name = os.path.basename(f)
            if name in done: continue
            conn.execute(open(f).read())
            conn.execute("INSERT INTO schema_migrations VALUES (%s)", (name,))
            print("applied", name)

if __name__ == "__main__":
    run(os.environ["DATABASE_URL"])
