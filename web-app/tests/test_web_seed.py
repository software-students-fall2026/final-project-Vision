"""seed test"""

from werkzeug.security import check_password_hash

import seed


def test_seed_usr(db, fs):
    user_id = seed.seed(db, fs)
    user = db.users.find_one({"username": seed.DEMO_USERNAME})
    assert str(user["_id"]) == user_id
    assert check_password_hash(user["password_hash"], seed.DEMO_PASSWORD)
    images = list(db.images.find({"user_id": user_id}))
    assert len(images) == 2
    assert fs.get(images[0]["file_id"]).read() == seed.TINY_PNG


def test_seed_idempotency(db, fs):
    assert seed.seed(db, fs) == seed.seed(db, fs)
    assert db.users.count_documents({}) == 1
    assert db.images.count_documents({}) == 2
