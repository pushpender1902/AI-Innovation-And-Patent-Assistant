"""
Run once to add the full_report column to the existing ideas table.
Safe to re-run — skips silently if column already exists.
"""
from database.db import engine
from sqlalchemy import text

with engine.connect() as conn:
    try:
        conn.execute(text("ALTER TABLE ideas ADD COLUMN full_report TEXT"))
        conn.commit()
        print("Migration complete: added full_report column to ideas table.")
    except Exception as e:
        print(f"Skipped (already exists): {e}")
