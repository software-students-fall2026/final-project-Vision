"""seed"""

import base64
import os
from datetime import datetime, timezone

import gridfs
import pymongo
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

DEMO_USERNAME = "demo"
DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demo1234"

# filler 1-by-1 p. n. g.
TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGA"
    "hKmMIQAAAABJRU5ErkJggg=="
)


def seed(db, fs):
    user = db.users.find_one({"username": DEMO_USERNAME})
    if user is None:
        user_id = db.users.insert_one(
            {
                "username": DEMO_USERNAME,
                "email": DEMO_EMAIL,
                "password_hash": generate_password_hash(DEMO_PASSWORD),
            }
        ).inserted_id
    else:
        user_id = user["_id"]
    user_id = str(user_id)

    if db.images.count_documents({"user_id": user_id}) == 0:
        for i in (1, 2):
            filename = f"sample-{i}.png"
            file_id = fs.put(TINY_PNG, filename=filename, content_type="image/png")
            db.images.insert_one(
                {
                    "user_id": user_id,
                    "title": f"Sample {i}",
                    "misc": "seed data",
                    "filename": filename,
                    "file_id": file_id,
                    "classification": "pending",
                    "created_at": datetime.now(timezone.utc),
                }
            )
    return user_id


if __name__ == "__main__": # pragma: no cover
    load_dotenv()
    database = pymongo.MongoClient(os.getenv("MONGO_URI"))[os.getenv("MONGO_DBNAME")]
    seed(database, gridfs.GridFS(database))
    print(f"Seeded. Log in as {DEMO_USERNAME} / {DEMO_PASSWORD}")
