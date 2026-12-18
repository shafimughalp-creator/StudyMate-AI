"""Unit tests for the optional local OCR stack (no Tesseract required)."""

from __future__ import annotations

import io
import sys
from types import SimpleNamespace

import pytest

from studymate.imaging.ocr import (
    OcrError,
    OcrUnavailableError,
    extract_text,
    load_image,
    ocr_available,
)


def _png_bytes() -> bytes:
    return _image_bytes("PNG")


def _image_bytes(fmt: str) -> bytes:
    from PIL import Image

    image = Image.new("RGB", (10, 10), "white")
    buffer = io.BytesIO()
    image.save(buffer, format=fmt)
    return buffer.getvalue()


def test_available_false_without_tesseract_binary(monkeypatch):
    monkeypatch.setattr("studymate.imaging.ocr.shutil.which", lambda _name: None)
    assert ocr_available() is False


def test_available_false_without_pytesseract(monkeypatch):
    monkeypatch.setattr("studymate.imaging.ocr.shutil.which", lambda _name: "tesseract")
    monkeypatch.setitem(sys.modules, "pytesseract", None)
    assert ocr_available() is False


def test_extract_raises_unavailable(monkeypatch):
    monkeypatch.setattr("studymate.imaging.ocr.shutil.which", lambda _name: None)
    with pytest.raises(OcrUnavailableError):
        extract_text(_png_bytes())


def test_extract_success_cleans_lines(monkeypatch):
    fake = SimpleNamespace(image_to_string=lambda _image: "  Hello\n\nWorld  \n")
    monkeypatch.setattr("studymate.imaging.ocr.shutil.which", lambda _name: "tesseract")
    monkeypatch.setitem(sys.modules, "pytesseract", fake)
    assert extract_text(_png_bytes()) == "Hello\nWorld"


def test_extract_empty_result(monkeypatch):
    fake = SimpleNamespace(image_to_string=lambda _image: "   \n")
    monkeypatch.setattr("studymate.imaging.ocr.shutil.which", lambda _name: "tesseract")
    monkeypatch.setitem(sys.modules, "pytesseract", fake)
    with pytest.raises(OcrError):
        extract_text(_png_bytes())


def test_extract_invalid_image(monkeypatch):
    fake = SimpleNamespace(image_to_string=lambda _image: "text")
    monkeypatch.setattr("studymate.imaging.ocr.shutil.which", lambda _name: "tesseract")
    monkeypatch.setitem(sys.modules, "pytesseract", fake)
    with pytest.raises(OcrError):
        extract_text(b"not an image")


def test_extract_empty_bytes():
    with pytest.raises(OcrError):
        extract_text(b"")


def test_load_image_accepts_common_formats():
    for fmt in ("PNG", "JPEG", "GIF", "BMP", "TIFF", "WEBP"):
        image = load_image(_image_bytes(fmt))
        assert image.size == (10, 10)


def test_load_image_rejects_non_image():
    with pytest.raises(OcrError):
        load_image(b"plain text, not an image")


def test_load_image_rejects_empty():
    with pytest.raises(OcrError):
        load_image(b"")


class FakeUpload:
    def __init__(self, data: bytes):
        self._data = data

    def getvalue(self) -> bytes:
        return self._data


def _ocr_ready(monkeypatch, text: str = "Extracted notes") -> None:
    fake = SimpleNamespace(image_to_string=lambda _image: text)
    monkeypatch.setattr("studymate.imaging.ocr.shutil.which", lambda _name: "tesseract")
    monkeypatch.setitem(sys.modules, "pytesseract", fake)


def test_consume_image_merges_text_and_detaches(monkeypatch):
    from studymate.ui.image_input import IMAGE_GENERATION_KEY, consume_attached_image

    _ocr_ready(monkeypatch)
    state = {"sm_image_upload_0": FakeUpload(_png_bytes())}
    topic, notice = consume_attached_image(state, "Explain this")
    assert topic == "Explain this\nExtracted notes"
    assert notice is None
    assert state[IMAGE_GENERATION_KEY] == 1
    # The abandoned upload is never consumed twice.
    assert consume_attached_image(state, topic) == (topic, None)


def test_consume_without_image_is_noop():
    from studymate.ui.image_input import consume_attached_image

    assert consume_attached_image({}, "hello") == ("hello", None)


def test_consume_without_ocr_reports_notice(monkeypatch):
    from studymate.ui.image_input import IMAGE_GENERATION_KEY, consume_attached_image

    monkeypatch.setattr("studymate.imaging.ocr.shutil.which", lambda _name: None)
    state = {"sm_image_upload_0": FakeUpload(_png_bytes())}
    topic, notice = consume_attached_image(state, "hello")
    assert topic == "hello"
    assert notice
    assert state[IMAGE_GENERATION_KEY] == 1


def test_consume_unreadable_image_reports_notice(monkeypatch):
    from studymate.ui.image_input import consume_attached_image

    _ocr_ready(monkeypatch)
    state = {"sm_image_upload_0": FakeUpload(b"not an image")}
    topic, notice = consume_attached_image(state, "hello")
    assert topic == "hello"
    assert notice
