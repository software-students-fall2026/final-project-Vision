from unittest.mock import patch
from io import BytesIO

import pytest

from app import app


@pytest.fixture
def client():
    original = dict(app.config)
    yield app.test_client()
    app.config.clear()
    app.config.update(original)


def post_image(client, data=b"image"):
    return client.post(
        "/classify",
        data={"image": (BytesIO(data), "test.jpg")}
    )


def test_classify_ai_image(client):
    with patch("app.classify_image") as mock_classify, \
            patch("app.time.perf_counter", side_effect=[1.0, 1.25]):
        mock_classify.return_value = [
            {"label": "ai", "score": 0.95},
            {"label": "hum", "score": 0.05}
        ]

        response = post_image(client)

        assert response.status_code == 200
        assert response.get_json() == {
            "label": "ai",
            "confidence": 0.95,
            "processing_time_ms": 250.0
        }


def test_classify_human_image(client):
    with patch("app.classify_image") as mock_classify, \
            patch("app.time.perf_counter", side_effect=[2.0, 2.5]):
        mock_classify.return_value = [
            {"label": "ai", "score": 0.10},
            {"label": "hum", "score": 0.90}
        ]

        response = post_image(client)

        assert response.status_code == 200
        assert response.get_json() == {
            "label": "hum",
            "confidence": 0.90,
            "processing_time_ms": 500.0
        }


def test_missing_image(client):
    response = client.post("/classify")

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "No image provided"
    }


def test_invalid_image(client):
    response = post_image(client, b"invalid")

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Invalid image"
    }



def test_empty_image_rejected(client):
    with patch("app.classify_image") as mock_classify:
        response = post_image(client, b"")

        assert response.status_code == 400
        assert response.get_json() == {"error": "Empty image"}
        mock_classify.assert_not_called()


def test_image_over_limit_rejected(client):
    app.config["MAX_IMAGE_BYTES"] = 10

    with patch("app.classify_image") as mock_classify:
        response = post_image(client, b"x" * 11)

        assert response.status_code == 413
        assert response.get_json() == {
            "error": "Image too large",
            "max_bytes": 10
        }
        mock_classify.assert_not_called()


def test_image_at_limit_accepted(client):
    app.config["MAX_IMAGE_BYTES"] = 10

    with patch("app.classify_image") as mock_classify:
        mock_classify.return_value = [{"label": "ai", "score": 0.9}]

        response = post_image(client, b"x" * 10)

        assert response.status_code == 200
        mock_classify.assert_called_once()


def test_oversized_request_body_returns_json(client):
    app.config["MAX_IMAGE_BYTES"] = 10
    app.config["MAX_CONTENT_LENGTH"] = 100

    with patch("app.classify_image") as mock_classify:
        response = post_image(client, b"x" * 1000)

        assert response.status_code == 413
        assert response.get_json() == {
            "error": "Image too large",
            "max_bytes": 10
        }
        mock_classify.assert_not_called()


def test_stream_rewound_before_classification(client):
    def read_stream(stream):
        assert stream.read() == b"image-bytes"
        return [{"label": "ai", "score": 0.9}]

    with patch("app.classify_image", side_effect=read_stream):
        response = post_image(client, b"image-bytes")

        assert response.status_code == 200



def test_processing_time_is_measured_around_classification(client):
    calls = []

    def fake_perf_counter():
        calls.append("tick")
        return 10.0 if len(calls) == 1 else 10.0123

    def fake_classify(_stream):
        calls.append("classify")
        return [{"label": "ai", "score": 0.9}]

    with patch("app.classify_image", side_effect=fake_classify), \
            patch("app.time.perf_counter", side_effect=fake_perf_counter):
        response = post_image(client)

    assert calls == ["tick", "classify", "tick"]
    assert response.get_json()["processing_time_ms"] == 12.3


def test_processing_time_is_logged(client, caplog):
    with patch("app.classify_image") as mock_classify, \
            patch("app.time.perf_counter", side_effect=[0.0, 0.1]):
        mock_classify.return_value = [{"label": "hum", "score": 0.8}]

        with caplog.at_level("INFO", logger="app"):
            post_image(client)

    assert "as hum in 100.00 ms" in caplog.text


def test_processing_time_is_real_number(client):
    with patch("app.classify_image") as mock_classify:
        mock_classify.return_value = [{"label": "ai", "score": 0.9}]

        response = post_image(client)

    value = response.get_json()["processing_time_ms"]
    assert isinstance(value, (int, float))
    assert value >= 0