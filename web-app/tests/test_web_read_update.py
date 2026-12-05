"""r and u"""

import requests

import app as web_app


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status = status

    def raise_for_status(self):
        if self.status >= 400:
            raise requests.HTTPError(f"status {self.status}")

    def json(self):
        return self.payload

# r
def test_r_loginchk(client, image):
    resp = client.get(f"/images/{image['_id']}")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_r_img(logged_in, image):
    resp = logged_in.get(f"/images/{image['_id']}")
    assert resp.status_code == 200
    assert b"Cat" in resp.data
    assert b"pending" in resp.data


def test_r_conf(logged_in, db, image):
    db.images.update_one(
        {"_id": image["_id"]}, {"$set": {"classification": "ai", "confidence": 0.873}}
    )
    assert b"(87.3%)" in logged_in.get(f"/images/{image['_id']}").data


def test_r_404(logged_in, other_image):
    assert logged_in.get("/images/not-an-id").status_code == 404
    assert logged_in.get(f"/images/{other_image['_id']}").status_code == 404


# u - edit


def test_edit_form(logged_in, image):
    resp = logged_in.get(f"/images/{image['_id']}/edit")
    assert resp.status_code == 200
    assert b'value="Cat"' in resp.data


def test_edit_dbupdate(logged_in, db, image):
    resp = logged_in.post(
        f"/images/{image['_id']}/edit", data={"title": "  Dog ", "misc": "note"}
    )
    assert resp.status_code == 302
    doc = db.images.find_one({"_id": image["_id"]})
    assert doc["title"] == "Dog"
    assert doc["misc"] == "note"
    assert "updated_at" in doc


def test_edit_blanktitle(logged_in, db, image):
    url = f"/images/{image['_id']}/edit"
    assert logged_in.post(url, data={"title": "   "}).status_code == 400
    assert db.images.find_one({"_id": image["_id"]})["title"] == "Cat"


def test_edit_404(logged_in, db, other_image):
    resp = logged_in.post(f"/images/{other_image['_id']}/edit", data={"title": "hacked"})
    assert resp.status_code == 404
    assert db.images.find_one({"_id": other_image["_id"]})["title"] == "Secret"


# u - classify


def test_classify_saveresult(logged_in, db, image, monkeypatch):
    calls = {}

    def fake_post(url, files, timeout):
        calls["url"] = url
        calls["filename"] = files["image"][0]
        return FakeResponse({"label": "ai", "confidence": .9})

    monkeypatch.setattr(web_app.requests, "post", fake_post)
    resp = logged_in.post(f"/images/{image['_id']}/classify")

    assert resp.status_code == 302
    assert calls["url"].endswith("/classify")
    assert calls["filename"] == "cat.png"
    doc = db.images.find_one({"_id": image["_id"]})
    assert doc["classification"] == "ai"
    assert doc["confidence"] == .9
    assert "classified_at" in doc


def test_classify_mlerr(logged_in, db, image, monkeypatch):
    monkeypatch.setattr(
        web_app.requests, "post", lambda *a, **k: FakeResponse({"error": "x"}, status=500)
    )
    logged_in.post(f"/images/{image['_id']}/classify")
    doc = db.images.find_one({"_id": image["_id"]})
    assert doc["classification"] == "error"
    assert doc["confidence"] is None


def test_classify_ml_downerr(logged_in, db, image, monkeypatch):
    def boom(*args, **kwargs):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(web_app.requests, "post", boom)
    logged_in.post(f"/images/{image['_id']}/classify")
    assert db.images.find_one({"_id": image["_id"]})["classification"] == "error"


def test_classify_404(logged_in, other_image):
    assert logged_in.post(f"/images/{other_image['_id']}/classify").status_code == 404
