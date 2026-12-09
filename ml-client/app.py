from flask import Flask, request, jsonify
from PIL import UnidentifiedImageError
from classifier import classify_image, get_classifier

get_classifier()

app = Flask(__name__)


@app.route("/classify", methods=["POST"])
def classify():
    if "image" not in request.files:
        return jsonify({"error": "No image provided"}), 400

    image = request.files["image"]

    try:
        results = classify_image(image.stream)
        prediction = max(results, key=lambda result: result["score"])

        return jsonify({
            "label": prediction["label"],
            "confidence": prediction["score"]
        })

    except (UnidentifiedImageError, OSError):
        return jsonify({"error": "Invalid image"}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002
    )