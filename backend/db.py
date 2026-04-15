from pymongo import MongoClient, TEXT, ASCENDING, DESCENDING, GEOSPHERE
from pymongo.errors import CollectionInvalid
from dotenv import load_dotenv
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, "config", ".env"))

client = MongoClient(os.getenv("MONGO_URI"))
db     = client[os.getenv("DB_NAME")]

# ── JOBS COLLECTION with schema validation ──────────────────────────────
try:
    db.create_collection("jobs", validator={
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["title", "company", "location", "skills_required", "salary_min", "salary_max"],
            "properties": {
                "title":          {"bsonType": "string"},
                "company":        {"bsonType": "string"},
                "location":       {"bsonType": "string"},
                "skills_required":{"bsonType": "array"},
                "salary_min":     {"bsonType": "int"},
                "salary_max":     {"bsonType": "int"}
            }
        }
    })
    print("Created jobs collection with schema validation")
except CollectionInvalid:
    pass

jobs_col = db["jobs"]

# Text search index — search by title, skills, company, location
jobs_col.create_index([
    ("title",          TEXT),
    ("skills_required",TEXT),
    ("company",        TEXT),
    ("location",       TEXT)
], name="jobs_text_index", default_language="english")

# Geospatial index — find jobs near a city
jobs_col.create_index([("coordinates", GEOSPHERE)], name="jobs_geo_index")

# Compound indexes — fast filtering
jobs_col.create_index([("title", ASCENDING), ("location", ASCENDING)])
jobs_col.create_index([("salary_min", ASCENDING), ("salary_max", ASCENDING)])
jobs_col.create_index("skills_required")
jobs_col.create_index("experience")
jobs_col.create_index("posted_date", expireAfterSeconds=7776000, name="ttl_job_expiry")

# ── SKILLS GRAPH COLLECTION ─────────────────────────────────────────────
# Used for $graphLookup — skill relationships
try:
    db.create_collection("skills_graph")
except CollectionInvalid:
    pass

skills_col = db["skills_graph"]
skills_col.create_index("skill", unique=True)
skills_col.create_index("related_skills")

# ── ANALYTICS CACHE — TTL 1 hour ────────────────────────────────────────
try:
    db.create_collection("analytics_cache")
except CollectionInvalid:
    pass

cache_col = db["analytics_cache"]
cache_col.create_index("cached_at", expireAfterSeconds=3600, name="ttl_cache")
cache_col.create_index("key", unique=True)

# ── SEARCH LOGS ─────────────────────────────────────────────────────────
try:
    db.create_collection("search_logs")
except CollectionInvalid:
    pass

search_logs_col = db["search_logs"]
search_logs_col.create_index("searched_at", expireAfterSeconds=604800)

print("All TalentMap collections and indexes ready!")