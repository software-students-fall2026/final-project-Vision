import os
from datetime import datetime, timezone
import pymongo
import gridfs
import requests
from dotenv import load_dotenv
from flask import Flask, abort, render_template, request, redirect, url_for, Response
from bson.objectid import ObjectId
from bson.errors import InvalidId
import flask_login
from werkzeug.security import generate_password_hash, check_password_hash
from pymongo.errors import DuplicateKeyError
from pymongo.database import Database

load_dotenv()

connection = pymongo.MongoClient(os.getenv("MONGO_URI"))

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

db = connection[os.getenv("MONGO_DBNAME")]

fs = gridfs.GridFS(db) if isinstance(db, Database) else None

users = db.users
users.create_index("email", unique = True)

db.images.create_index([("user_id", pymongo.ASCENDING), ("created_at", pymongo.DESCENDING)])
ML_CLIENT_URL = os.getenv("ML_CLIENT_URL", "http://localhost:5002")

login_manager = flask_login.LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

class User(flask_login.UserMixin):
    def __init__(self, data):
        self.id = str(data["_id"])
        self.username = data["username"]
        self.email = data["email"]

@login_manager.user_loader
def load_user(user_id):
    try:
        data = users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        return None

    if data is None:
        return None
    
    return User(data)

@app.route("/")
def index():
    return redirect(url_for("login"))

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        if not username or not email or not password:
            return render_template("signup.html", error="missing fields")

        try:
            db.users.insert_one({
                "username": username,
                "email": email,
                "password_hash": generate_password_hash(password)
            })

            return redirect(url_for("login"))

        except DuplicateKeyError:
            return render_template("signup.html", error="user already exists")

    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        data = db.users.find_one({"username": username})

        if data and check_password_hash(data["password_hash"], password):
            flask_login.login_user(User(data))
            return redirect(url_for("home"))

        return render_template("login.html", error="incorrect username or password")

    return render_template("login.html")

@app.route("/logout")
@flask_login.login_required
def logout():
    flask_login.logout_user()
    return redirect(url_for("login"))

@app.route("/home")
@flask_login.login_required
def home():
    user_id = flask_login.current_user.id

    images = list(db.images.find({"user_id": user_id}).sort("created_at", -1))

    return render_template(
        "home.html",
        username=flask_login.current_user.username,
        images=images,
    )

@app.route("/add", methods=["POST"])
@flask_login.login_required
def add():
    title = request.form.get("title", "").strip()
    misc = request.form.get("misc", "").strip()
    file = request.files.get("image")

    if not title or not file or not file.filename:
        return redirect(url_for("home"))

    data = file.read()

    file_id = fs.put(
        data,
        filename=file.filename,
        content_type=file.mimetype,
    )

    label, score = request_classification(data, file.filename)

    db.images.insert_one({
        "user_id": flask_login.current_user.id,
        "title": title,
        "misc": misc,
        "filename": file.filename,
        "file_id": file_id,
        "classification": label,
        "confidence": round(float(score) * 100, 2),
    })

    return redirect(url_for("home"))

@app.route("/delete<image_id>", methods=["POST"])
@flask_login.login_required
def delete(image_id):
    img = db.images.find_one({"_id": ObjectId(image_id), "user_id": flask_login.current_user.id})
    if img:
        if img.get("file_id"):
            fs.delete(img["file_id"])
        db.images.delete_one({"_id": img["_id"]})
    return redirect(url_for("home"))

@app.route("/image/<file_id>")
@flask_login.login_required
def get_image(file_id):
    oid = ObjectId(file_id)
    img = db.images.find_one({"file_id": oid, "user_id": flask_login.current_user.id})

    if not img or not fs.exists(oid):
        return "Not found", 404

    res = fs.get(oid)
    return Response(res.read(), mimetype=res.content_type or "application/octet-stream")

def find_own_image(image_id):
    """Return the current user's image document, or None."""
    try:
        oid = ObjectId(image_id)
    except (InvalidId, TypeError):
        return None
    return db.images.find_one({"_id": oid, "user_id": flask_login.current_user.id})


def request_classification(data, filename):
    """Send image bytes to the ML client. Returns (label, confidence)."""
    resp = requests.post(
        f"{ML_CLIENT_URL}/classify",
        files={"image": (filename, data)},
        timeout=60,
    )
    resp.raise_for_status()
    body = resp.json()
    return body["label"], float(body["confidence"])


@app.route("/images/<image_id>")
@flask_login.login_required
def image_detail(image_id):
    img = find_own_image(image_id)
    if img is None:
        abort(404)
    return render_template("detail.html", image=img)


@app.route("/images/<image_id>/edit", methods=["GET", "POST"])
@flask_login.login_required
def edit_image(image_id):
    img = find_own_image(image_id)
    if img is None:
        abort(404)

    if request.method == "GET":
        return render_template("edit.html", image=img)

    title = request.form.get("title", "").strip()
    misc = request.form.get("misc", "").strip()
    if not title:
        return render_template("edit.html", image=img, error="Title is required."), 400

    db.images.update_one(
        {"_id": img["_id"]},
        {"$set": {"title": title, "misc": misc, "updated_at": datetime.now(timezone.utc)}},
    )
    return redirect(url_for("image_detail", image_id=image_id))


@app.route("/images/<image_id>/classify", methods=["POST"])
@flask_login.login_required
def classify_image(image_id):
    img = find_own_image(image_id)
    if img is None:
        abort(404)

    update = {"updated_at": datetime.now(timezone.utc)}
    try:
        data = fs.get(img["file_id"]).read()
        label, confidence = request_classification(data, img["filename"])
        update.update(
            {"classification": label, "confidence": confidence, "classified_at": update["updated_at"]}
        )
    except (requests.RequestException, KeyError, ValueError, gridfs.errors.NoFile):
        update.update({"classification": "error", "confidence": None})

    db.images.update_one({"_id": img["_id"]}, {"$set": update})
    return redirect(url_for("image_detail", image_id=image_id))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)