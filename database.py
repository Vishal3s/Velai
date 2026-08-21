import os
import logging
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING, TEXT
import certifi

load_dotenv()

logger = logging.getLogger(__name__)

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "job_agent_db")

class InMemoryCursor:
    def __init__(self, data: List[Dict[str, Any]]):
        self._data = list(data)

    def sort(self, key_or_list, direction=1):
        if isinstance(key_or_list, list) and len(key_or_list) > 0:
            sort_key = key_or_list[0][0]
            reverse = key_or_list[0][1] == DESCENDING
        elif isinstance(key_or_list, str):
            sort_key = key_or_list
            reverse = direction == DESCENDING
        else:
            return self

        def _get_sort_val(item):
            val = item.get(sort_key)
            return (val is None, val)

        self._data.sort(key=_get_sort_val, reverse=reverse)
        return self

    def limit(self, n: int):
        self._data = self._data[:n]
        return self

    def __iter__(self):
        return iter(self._data)

class InMemoryDeleteResult:
    def __init__(self, deleted_count: int):
        self.deleted_count = deleted_count

import json

BACKUP_DB_FILE = "in_memory_db_backup.json"

def _save_db_to_disk(db_instance):
    try:
        data = {}
        for col_name, col in db_instance._collections.items():
            data[col_name] = col._docs
        with open(BACKUP_DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, default=str, indent=2)
    except Exception as e:
        logger.warning(f"Failed to backup in-memory database to disk: {e}")

def _load_db_from_disk(db_instance):
    if os.path.exists(BACKUP_DB_FILE):
        try:
            with open(BACKUP_DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            for col_name, docs in data.items():
                col = db_instance[col_name]
                col._docs = docs
            logger.info("Successfully loaded persistent in-memory database backup from disk.")
        except Exception as e:
            logger.warning(f"Could not load in-memory database backup: {e}")

class InMemoryCollection:
    def __init__(self, name: str, parent_db=None):
        self.name = name
        self.parent_db = parent_db
        self._docs: List[Dict[str, Any]] = []

    def _matches_filter(self, doc: Dict[str, Any], filter_dict: Dict[str, Any]) -> bool:
        if not filter_dict:
            return True
        if "$or" in filter_dict:
            or_conditions = filter_dict["$or"]
            if any(self._matches_filter(doc, cond) for cond in or_conditions):
                return True
            return False
        for k, v in filter_dict.items():
            if doc.get(k) != v:
                return False
        return True

    def find_one(self, filter_dict: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        filter_dict = filter_dict or {}
        for doc in self._docs:
            if self._matches_filter(doc, filter_dict):
                return dict(doc)
        return None

    def find(self, filter_dict: Dict[str, Any] = None) -> InMemoryCursor:
        filter_dict = filter_dict or {}
        matched = [dict(doc) for doc in self._docs if self._matches_filter(doc, filter_dict)]
        return InMemoryCursor(matched)

    def insert_one(self, document: Dict[str, Any]):
        doc_copy = dict(document)
        if "_id" not in doc_copy and "id" in doc_copy:
            doc_copy["_id"] = doc_copy["id"]
        self._docs.append(doc_copy)
        if self.parent_db:
            _save_db_to_disk(self.parent_db)
        return doc_copy

    def update_one(self, filter_dict: Dict[str, Any], update_dict: Dict[str, Any], upsert: bool = False):
        existing = self.find_one(filter_dict)
        set_fields = update_dict.get("$set", {})
        if existing:
            for doc in self._docs:
                if self._matches_filter(doc, filter_dict):
                    doc.update(set_fields)
                    break
        elif upsert:
            new_doc = dict(filter_dict)
            new_doc.update(set_fields)
            if "_id" not in new_doc and "id" in new_doc:
                new_doc["_id"] = new_doc["id"]
            self._docs.append(new_doc)
        if self.parent_db:
            _save_db_to_disk(self.parent_db)

    def delete_one(self, filter_dict: Dict[str, Any]):
        count = 0
        for i, doc in enumerate(self._docs):
            if self._matches_filter(doc, filter_dict):
                del self._docs[i]
                count = 1
                break
        if self.parent_db:
            _save_db_to_disk(self.parent_db)
        return InMemoryDeleteResult(count)

    def create_index(self, keys, **kwargs):
        pass

class InMemoryDatabase:
    def __init__(self, name: str):
        self.name = name
        self._collections: Dict[str, InMemoryCollection] = {}
        _load_db_from_disk(self)

    def __getattr__(self, item: str) -> InMemoryCollection:
        if item not in self._collections:
            self._collections[item] = InMemoryCollection(item, parent_db=self)
        return self._collections[item]

    def __getitem__(self, item: str) -> InMemoryCollection:
        return self.__getattr__(item)

client = None
db = None

if MONGODB_URI and "<db_password>" not in MONGODB_URI:
    try:
        if "mongodb+srv" in MONGODB_URI or "tls=true" in MONGODB_URI.lower():
            client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=4000, tlsCAFile=certifi.where())
        else:
            client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=4000)
        
        # Ping check
        client.admin.command('ping')
        db = client[MONGODB_DB_NAME]
        logger.info(f"Successfully connected to MongoDB Atlas database '{MONGODB_DB_NAME}'.")
    except Exception as e:
        logger.warning(f"Could not connect to MongoDB Atlas at {MONGODB_URI}: {e}")
        db = None

if db is None:
    try:
        client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2000)
        client.admin.command('ping')
        db = client[MONGODB_DB_NAME]
        logger.info(f"Connected to local MongoDB database instance '{MONGODB_DB_NAME}'.")
    except Exception as local_err:
        logger.warning(f"Local MongoDB instance not available ({local_err}). Using resilient in-memory database fallback.")
        db = InMemoryDatabase(MONGODB_DB_NAME)

def init_mongo_indexes():
    """Initializes MongoDB indexes for high-performance querying."""
    if db is None:
        return
    try:
        db.users.create_index([("email", ASCENDING)], unique=True)
        db.saved_jobs.create_index([("user_id", ASCENDING), ("job_id", ASCENDING)])
        db.saved_jobs.create_index([("user_id", ASCENDING)])
        db.applications.create_index([("user_id", ASCENDING), ("job_id", ASCENDING)])
        db.applications.create_index([("user_id", ASCENDING)])
        db.cached_jobs.create_index([("id", ASCENDING)], unique=True)
        db.subscriptions.create_index([("email", ASCENDING)])
        logger.info("Successfully initialized database collections and indexes.")
    except Exception as idx_err:
        logger.warning(f"Note on creating indexes: {idx_err}")

def get_db():
    """Dependency that yields MongoDB database instance for FastAPI requests."""
    return db
