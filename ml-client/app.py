import logging
import os
import time

from flask import Flask, request, jsonify
from PIL import UnidentifiedImageError
from werkzeug.exceptions import RequestEntityTooLarge

from classifier import classify_image, get_classifier

logger = logging.getLogger(__name__)

DEFAULT_MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB
MULTIPART_OVERHEAD_BYTES = 64 * 1024  # room for form boundaries and headers

get_classifier()

app = Flask(__name__)
app.config["MAX_IMAGE_BYTES"] = int(
    os.environ.get("MAX_IMAGE_BYTES", DEFAULT_MAX_IMAGE_BYTES)
)

app.config["MAX_CONTENT_LENGTH"] = (
    app.config["MAX_IMAGE_BYTES"] + MULTIPART_OVERHEAD_BYTES
)


def get_upload_size(file_storage):
    stream = file_storage.stream
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)
    return size


def image_too_large_response():
    return jsonify({
        "error": "Image too large",
        "max_bytes": app.config["MAX_IMAGE_BYTES"]
    }), 413


@app.errorhandler(RequestEntityTooLarge)
def handle_request_too_large(_error):
    return image_too_large_response()


@app.route("/classify", methods=["POST"])
def classify():
    if "image" not in request.files:
        return jsonify({"error": "No image provided"}), 400

    image = request.files["image"]

    size = get_upload_size(image)
    if size == 0:
        return jsonify({"error": "Empty image"}), 400
    if size > app.config["MAX_IMAGE_BYTES"]:
        return image_too_large_response()

    try:
        start = time.perf_counter()
        results = classify_image(image.stream)
        processing_time_ms = round((time.perf_counter() - start) * 1000, 2)

        prediction = max(results, key=lambda result: result["score"])

        logger.info(
            "Classified image (%d bytes) as %s in %.2f ms",
            size, prediction["label"], processing_time_ms
        )

        return jsonify({
            "label": prediction["label"],
            "confidence": prediction["score"],
            "processing_time_ms": processing_time_ms
        })

    except (UnidentifiedImageError, OSError):
        return jsonify({"error": "Invalid image"}), 400


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="0.0.0.0", port=5002)