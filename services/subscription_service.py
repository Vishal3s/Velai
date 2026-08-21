import json
import os
import re
import uuid
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime

from database import get_db

logger = logging.getLogger(__name__)

DB_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "subscriptions.json")

class SubscriptionService:
    def __init__(self, db_path: str = DB_FILE):
        self.db_path = db_path

    @staticmethod
    def validate_email(email: str) -> bool:
        """RFC 5322 compliant regex for email validation."""
        pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
        return bool(re.match(pattern, email.strip()))

    def subscribe(self, email: str, role: str, location: Optional[str] = "") -> Tuple[bool, str, Dict]:
        """
        Subscribes a user email for a job role & location in MongoDB.
        Prevents duplicate active subscriptions for the same email + role.
        """
        email_clean = email.strip().lower()
        role_clean = role.strip().title()
        loc_clean = (location or "").strip().title()

        if not self.validate_email(email_clean):
            return False, "Invalid email address format.", {}

        if not role_clean:
            return False, "Job role is required for subscription.", {}

        db = get_db()
        if db is not None:
            # Check for duplicates in MongoDB
            existing = db.subscriptions.find_one({
                "email": email_clean,
                "role": {"$regex": f"^{re.escape(role_clean)}$", "$options": "i"},
                "active": True
            })
            if existing:
                existing["_id"] = str(existing.get("_id", ""))
                return False, f"You are already subscribed to alert updates for '{role_clean}'.", existing

            token = str(uuid.uuid4())
            new_sub = {
                "id": str(uuid.uuid4()),
                "email": email_clean,
                "role": role_clean,
                "location": loc_clean,
                "unsubscribe_token": token,
                "active": True,
                "created_at": datetime.now().isoformat()
            }

            db.subscriptions.insert_one(new_sub)
            new_sub.pop("_id", None)
            return True, f"Successfully subscribed {email_clean} for '{role_clean}' job alerts!", new_sub

        return False, "Database connection unavailable.", {}

    def unsubscribe(self, token: str) -> Tuple[bool, str]:
        """Deactivates a subscription by token in MongoDB."""
        db = get_db()
        if db is not None:
            result = db.subscriptions.update_one(
                {"unsubscribe_token": token},
                {"$set": {"active": False, "unsubscribed_at": datetime.now().isoformat()}}
            )
            if result.modified_count > 0 or result.matched_count > 0:
                return True, "You have been successfully unsubscribed from job alert notifications."

        return False, "Invalid or expired unsubscribe link."

    def get_subscribers_for_jobs(self, role: str, location: Optional[str] = "") -> List[Dict]:
        """Fetches active subscribers matching role & location from MongoDB."""
        db = get_db()
        matched = []
        if db is not None:
            role_lower = role.strip().lower()
            cursor = db.subscriptions.find({"active": True})
            for sub in cursor:
                sub_role = sub.get("role", "").lower()
                if sub_role in role_lower or role_lower in sub_role:
                    sub["_id"] = str(sub.get("_id", ""))
                    matched.append(sub)
        return matched
