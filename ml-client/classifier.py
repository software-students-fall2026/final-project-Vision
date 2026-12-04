from transformers import pipeline
from PIL import Image

MODEL_NAME = "Ateeqq/ai-vs-human-image-detector"

classifier = None


def get_classifier():
    global classifier

    if classifier is None:
        classifier = pipeline(
            "image-classification",
            model=MODEL_NAME
        )

    return classifier


def classify_image(image_path):
    with Image.open(image_path) as image:
        image = image.convert("RGB")
        results = get_classifier()(image)

    return results