from unittest.mock import patch
from PIL import Image
import classifier


def test_get_classifier():
    with patch("classifier.pipeline") as mock_pipeline:
        with patch("classifier.classifier", None):
            result = classifier.get_classifier()

            assert result == mock_pipeline.return_value
            mock_pipeline.assert_called_once_with(
                "image-classification",
                model=classifier.MODEL_NAME
            )

            classifier.get_classifier()
            assert mock_pipeline.call_count == 1


def test_classify_image(tmp_path):
    image_path = tmp_path / "test.jpg"
    Image.new("RGB", (100, 100)).save(image_path)

    expected = [
        {"label": "ai", "score": 0.95},
        {"label": "hum", "score": 0.05}
    ]

    with patch("classifier.get_classifier") as mock_get:
        mock_get.return_value.return_value = expected

        result = classifier.classify_image(image_path)

        assert result == expected
        mock_get.return_value.assert_called_once()