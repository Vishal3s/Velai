import os
import unittest
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from database import get_db, init_mongo_indexes
import db_models
from services.auth_service import hash_password, verify_password

class TestMongoDBMigration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_mongo_indexes()
        cls.db = get_db()
        if cls.db is None:
            raise RuntimeError("Database connection not available for tests.")

    def test_01_user_crud(self):
        """Test User creation, query, password verification, and update in MongoDB."""
        test_email = f"test_migrated_user_{int(datetime.utcnow().timestamp())}@example.com"
        pwd = "SecretPassword123"
        hashed = hash_password(pwd)

        # 1. Create User
        user = db_models.User(email=test_email, full_name="Migrated Test User", hashed_password=hashed)
        self.db.users.insert_one(user.to_dict())

        # 2. Retrieve User
        doc = self.db.users.find_one({"email": test_email})
        self.assertIsNotNone(doc)
        fetched_user = db_models.User.from_dict(doc)
        self.assertEqual(fetched_user.email, test_email)
        self.assertTrue(verify_password(pwd, fetched_user.hashed_password))

        # 3. Update User
        self.db.users.update_one({"email": test_email}, {"$set": {"full_name": "Updated Name"}})
        updated_doc = self.db.users.find_one({"email": test_email})
        self.assertEqual(updated_doc["full_name"], "Updated Name")

        # Clean up
        self.db.users.delete_one({"email": test_email})

    def test_02_saved_job_crud(self):
        """Test Saved Job insert, query, and deletion in MongoDB."""
        user_id = "test_user_99"
        job_id = "test_job_101"

        saved_job = db_models.SavedJob(
            user_id=user_id,
            job_id=job_id,
            title="Senior Python Developer",
            company="Atlas Tech",
            location="Remote",
            salary="$120,000",
            job_url="https://example.com/job/101",
            source="LinkedIn"
        )

        # 1. Insert
        self.db.saved_jobs.insert_one(saved_job.to_dict())

        # 2. Query
        doc = self.db.saved_jobs.find_one({"user_id": user_id, "job_id": job_id})
        self.assertIsNotNone(doc)
        self.assertEqual(doc["title"], "Senior Python Developer")

        # 3. Delete
        del_res = self.db.saved_jobs.delete_one({"user_id": user_id, "job_id": job_id})
        self.assertEqual(del_res.deleted_count, 1)

    def test_03_application_tracker_crud(self):
        """Test Application Tracker insert, status update, and deletion in MongoDB."""
        user_id = "test_user_99"
        job_id = "test_app_job_202"

        app = db_models.ApplicationTracker(
            user_id=user_id,
            job_id=job_id,
            title="Frontend React Engineer",
            company="Web Corp",
            job_url="https://example.com/job/202",
            source="Naukri",
            status="Applied",
            notes="Initial submission"
        )

        # 1. Insert Application
        self.db.applications.insert_one(app.to_dict())

        # 2. Update Status
        self.db.applications.update_one(
            {"user_id": user_id, "job_id": job_id},
            {"$set": {"status": "Interviewing", "notes": "First round scheduled"}}
        )

        doc = self.db.applications.find_one({"user_id": user_id, "job_id": job_id})
        self.assertIsNotNone(doc)
        self.assertEqual(doc["status"], "Interviewing")
        self.assertEqual(doc["notes"], "First round scheduled")

        # Clean up
        self.db.applications.delete_one({"user_id": user_id, "job_id": job_id})

if __name__ == "__main__":
    unittest.main()
