"""test prep code"""

import os
import sys

import gridfs
import mongomock
import mongomock.gridfs
import pytest

WEB_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WEB_APP_DIR)

os.environ["MONGO_URI"] = "mongodb://localhost:27017"
os.environ["MONGO_DBNAME"] = "test_db"
os.environ["SECRET_KEY"] = "test-secret"

mongomock.gridfs.enable_gridfs_integration()
with mongomock.patch(servers=(("localhost", 27017),)):
    import app as web_app

web_app.fs = gridfs.GridFS(web_app.db)

PNG_BYTES = b"\x89PNG\r\n\x1a\nfake-bytes"


@pytest.fixture(autouse=True)
def clean_db():
    """empty every collection bet. tests"""
    for name in web_app.db.list_collection_names():
        web_app.db[name].delete_many({})
    yield


@pytest.fixture
def db():
    return web_app.db


@pytest.fixture
def fs():
    return web_app.fs


@pytest.fixture
def client():
    web_app.app.config["TESTING"] = True
    return web_app.app.test_client()


def make_user(db, username):
    return str(
        db.users.insert_one(
            {"username": username, "email": f"{username}@example.com", "password_hash": "x"}
        ).inserted_id
    )


@pytest.fixture
def user_id(db):
    return make_user(db, "alice")


@pytest.fixture
def other_user_id(db):
    return make_user(db, "bob")


@pytest.fixture
def logged_in(client, user_id):
    with client.session_transaction() as sess:
        sess["_user_id"] = user_id
        sess["_fresh"] = True
    return client


def make_image(db, fs, owner_id, title="Cat"):
    file_id = fs.put(PNG_BYTES, filename="cat.png", content_type="image/png")
    doc = {
        "user_id": owner_id,
        "title": title,
        "misc": "",
        "filename": "cat.png",
        "file_id": file_id,
        "classification": "pending",
    }
    doc["_id"] = db.images.insert_one(doc).inserted_id
    return doc


@pytest.fixture
def image(db, fs, user_id):
    return make_image(db, fs, user_id)


@pytest.fixture
def other_image(db, fs, other_user_id):
    return make_image(db, fs, other_user_id, title="Secret")
