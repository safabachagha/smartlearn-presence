import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env")

engine = create_engine(DATABASE_URL)
with engine.connect() as connection:
    connection.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS photo_url VARCHAR(255);"))
    connection.execute(text("ALTER TABLE attendances ADD COLUMN IF NOT EXISTS snapshot_url VARCHAR(255);"))
    connection.commit()
print("Columns updated successfully!")
