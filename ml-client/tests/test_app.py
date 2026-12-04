from unittest.mock import patch
from io import BytesIO
from app import app


def test_classify_ai_image():
    with patch("app.classify_image") as mock_classify:
        mock_classify.return_value = [
            {"label": "ai", "score": 0.95},
            {"label": "hum", "score": 0.05}
        ]

        response = app.test_client().post(
            "/classify",
            data={"image": (BytesIO(b"image"), "test.jpg")}
        )

        assert response.status_code == 200
        assert response.get_json() == {
            "label": "ai",
            "confidence": 0.95
        }


def test_classify_human_image():
    with patch("app.classify_image") as mock_classify:
        mock_classify.return_value = [
            {"label": "ai", "score": 0.10},
            {"label": "hum", "score": 0.90}
        ]

        response = app.test_client().post(
            "/classify",
            data={"image": (BytesIO(b"image"), "test.jpg")}
        )

        assert response.status_code == 200
        assert response.get_json() == {
            "label": "hum",
            "confidence": 0.90
        }


def test_missing_image():
    response = app.test_client().post("/classify")

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "No image provided"
    }


def test_invalid_image():
    response = app.test_client().post(
        "/classify",
        data={"image": (BytesIO(b"invalid"), "test.jpg")}
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Invalid image"
    }