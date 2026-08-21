import os
import json
import logging
from datetime import datetime
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING
import certifi

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MigratePGToMongo")

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "job_agent_db")

if not MONGODB_URI or "<db_password>" in MONGODB_URI:
    logger.warning("No valid MONGODB_URI found in .env or contains placeholder '<db_password>'. Skipping remote migration.")
    MONGODB_URI = "mongodb://localhost:27017"

try:
    if "mongodb+srv" in MONGODB_URI or "tls=true" in MONGODB_URI.lower():
        mongo_client = MongoClient(MONGODB_URI, tlsCAFile=certifi.where())
    else:
        mongo_client = MongoClient(MONGODB_URI)
except Exception:
    mongo_client = MongoClient(MONGODB_URI, tlsCAFile=certifi.where())

mongo_db = mongo_client[MONGODB_DB_NAME]

def migrate_subscriptions():
    """Migrates subscriptions from subscriptions.json into MongoDB 'subscriptions' collection."""
    sub_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "subscriptions.json")
    if os.path.exists(sub_file):
        try:
            with open(sub_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                subs = data.get("subscriptions", [])
                if subs:
                    for sub in subs:
                        token = sub.get("unsubscribe_token")
                        mongo_db.subscriptions.update_one(
                            {"unsubscribe_token": token},
                            {"$set": sub},
                            upsert=True
                        )
                    logger.info(f"Successfully migrated {len(subs)} email subscriptions into MongoDB.")
        except Exception as e:
            logger.error(f"Error migrating subscriptions: {e}")

def migrate_sql_data():
    """Reads existing SQLite / PostgreSQL database data and populates MongoDB collections."""
    try:
        from sqlalchemy import create_engine, inspect, text
        from sqlalchemy.orm import sessionmaker

        sql_url = os.getenv("DATABASE_URL", "sqlite:///./job_agent.db")
        if sql_url.startswith("sqlite") and not os.path.exists("./job_agent.db"):
            logger.info("No local SQLite database file found to migrate.")
            return

        engine = create_engine(sql_url)
        inspector = inspect(engine)

        tables = inspector.get_table_names()
        logger.info(f"Detected SQL tables to migrate: {tables}")

        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()

        # Migrate Users
        if "users" in tables:
            rows = session.execute(text("SELECT id, email, full_name, hashed_password, is_active, created_at FROM users")).fetchall()
            for r in rows:
                user_doc = {
                    "id": str(r[0]),
                    "email": r[1],
                    "full_name": r[2],
                    "hashed_password": r[3],
                    "is_active": bool(r[4]),
                    "created_at": r[5] if isinstance(r[5], datetime) else datetime.utcnow()
                }
                mongo_db.users.update_one({"email": user_doc["email"]}, {"$set": user_doc}, upsert=True)
            logger.info(f"Migrated {len(rows)} user records into MongoDB.")

        # Migrate Saved Jobs
        if "saved_jobs" in tables:
            rows = session.execute(text("SELECT id, user_id, job_id, title, company, location, salary, job_url, source, saved_at FROM saved_jobs")).fetchall()
            for r in rows:
                saved_doc = {
                    "id": str(r[0]),
                    "user_id": str(r[1]) if r[1] is not None else None,
                    "job_id": str(r[2]),
                    "title": r[3],
                    "company": r[4],
                    "location": r[5],
                    "salary": r[6],
                    "job_url": r[7],
                    "source": r[8],
                    "saved_at": r[9] if isinstance(r[9], datetime) else datetime.utcnow()
                }
                mongo_db.saved_jobs.update_one({"id": saved_doc["id"]}, {"$set": saved_doc}, upsert=True)
            logger.info(f"Migrated {len(rows)} saved job records into MongoDB.")

        # Migrate Application Tracker
        if "applications" in tables:
            rows = session.execute(text("SELECT id, user_id, job_id, title, company, location, job_url, source, status, notes, applied_at, updated_at FROM applications")).fetchall()
            for r in rows:
                app_doc = {
                    "id": str(r[0]),
                    "user_id": str(r[1]) if r[1] is not None else None,
                    "job_id": str(r[2]),
                    "title": r[3],
                    "company": r[4],
                    "location": r[5],
                    "job_url": r[6],
                    "source": r[7],
                    "status": r[8],
                    "notes": r[9],
                    "applied_at": r[10] if isinstance(r[10], datetime) else datetime.utcnow(),
                    "updated_at": r[11] if isinstance(r[11], datetime) else datetime.utcnow()
                }
                mongo_db.applications.update_one({"id": app_doc["id"]}, {"$set": app_doc}, upsert=True)
            logger.info(f"Migrated {len(rows)} job application tracking records into MongoDB.")

        # Migrate Cached Jobs
        if "cached_jobs" in tables:
            rows = session.execute(text("SELECT id, title, company, location, salary, experience_required, skills, description, job_url, source, posted_date, created_at FROM cached_jobs")).fetchall()
            for r in rows:
                cached_doc = {
                    "id": str(r[0]),
                    "title": r[1],
                    "company": r[2],
                    "location": r[3],
                    "salary": r[4],
                    "experience_required": r[5],
                    "skills": r[6],
                    "description": r[7],
                    "job_url": r[8],
                    "source": r[9],
                    "posted_date": r[10],
                    "created_at": r[11] if isinstance(r[11], datetime) else datetime.utcnow()
                }
                mongo_db.cached_jobs.update_one({"id": cached_doc["id"]}, {"$set": cached_doc}, upsert=True)
            logger.info(f"Migrated {len(rows)} cached job posts into MongoDB.")

        session.close()
    except Exception as e:
        logger.warning(f"Notice during SQL data migration: {e}")

def create_indexes():
    """Creates appropriate MongoDB indexes."""
    mongo_db.users.create_index([("email", ASCENDING)], unique=True)
    mongo_db.saved_jobs.create_index([("user_id", ASCENDING), ("job_id", ASCENDING)])
    mongo_db.applications.create_index([("user_id", ASCENDING), ("status", ASCENDING)])
    mongo_db.cached_jobs.create_index([("id", ASCENDING)], unique=True)
    mongo_db.cached_jobs.create_index([("posted_date", DESCENDING)])
    mongo_db.subscriptions.create_index([("email", ASCENDING)])
    mongo_db.subscriptions.create_index([("unsubscribe_token", ASCENDING)], unique=True)
    logger.info("Created MongoDB indexes successfully.")

if __name__ == "__main__":
    logger.info("Starting PostgreSQL to MongoDB Atlas data migration...")
    try:
        # Verify connection & credentials before operations
        mongo_client.admin.command('ping')
        create_indexes()
        migrate_subscriptions()
        migrate_sql_data()
        logger.info("Migration complete!")
    except Exception as err:
        if "bad auth" in str(err) or "authentication failed" in str(err):
            logger.error("\n" + "="*70)
            logger.error("MONGODB ATLAS AUTHENTICATION ERROR (bad auth)")
            logger.error("Reason: The database username or password in .env is incorrect.")
            logger.error("Fix Steps:")
            logger.error(" 1. Go to MongoDB Atlas (https://cloud.mongodb.com)")
            logger.error(" 2. Click 'Security' -> 'Database Access' in the left menu")
            logger.error(" 3. Verify user 'vishales123' exists and reset its password")
            logger.error(" 4. Update MONGODB_URI in your .env file with the correct password:")
            logger.error("    MONGODB_URI=mongodb+srv://vishales123:<YOUR_CORRECT_PASSWORD>@cluster0.pfme8.mongodb.net/?retryWrites=true&w=majority")
            logger.error(" 5. If your password has special characters (@, #, :, /, ?, =), URL-encode them.")
            logger.error("="*70 + "\n")
        else:
            logger.error(f"Migration failed due to connection error: {err}")

