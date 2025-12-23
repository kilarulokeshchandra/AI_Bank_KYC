import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import time
import sys

# IMPORTANT: Use the service name "postgres" from docker-compose, not localhost
DATABASE_URL = os.environ.get("DATABASE_URL") or "postgresql+psycopg2://kyc_user:kyc_pass@postgres:5432/kyc_db"

# Create engine and wait for DB to become available (retry loop)
engine = create_engine(DATABASE_URL)
max_tries = 12
for i in range(1, max_tries + 1):
    try:
        conn = engine.connect()
        conn.close()
        break
    except Exception as e:
        wait = 3
        print(f"Database unavailable (attempt {i}/{max_tries}): {e}")
        if i == max_tries:
            print("Could not connect to the database after multiple attempts, exiting.")
            sys.exit(1)
        time.sleep(wait)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
