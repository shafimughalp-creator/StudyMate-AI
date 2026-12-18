"""Optional local OCR for uploaded study images.

Tesseract is a free, open-source OCR engine. The Python wrapper
(``pytesseract``) and the engine binary are optional: when either is missing
the app explains how to enable image-to-text instead of failing. Nothing is
sent to any provider; OCR runs locally.
"""

from __future__ import annotations

import io
import shutil
from pathlib import Path

# Tesseract installers on Windows do not always update the PATH of an
# already-running process, so common install locations are checked too.
_COMMON_TESSERACT_PATHS = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
)


class OcrUnavailableError(Exception):
    """Raised when the optional OCR stack is not installed."""

    user_message = (
        "Image text extraction is not available in this environment yet. "
        "Install the free Tesseract OCR engine and the `pytesseract` Python package to enable it."
    )


class OcrError(Exception):
    """Raised when OCR runs but cannot read usable text."""

    user_message = (
        "No readable text was found in that image. Try a sharper, well-lit photo "
        "of the page you want to study."
    )


def find_tesseract() -> str | None:
    """Locate the Tesseract engine: PATH first, then common Windows installs."""
    found = shutil.which("tesseract")
    if found:
        return found
    for candidate in _COMMON_TESSERACT_PATHS:
        if Path(candidate).is_file():
            return candidate
    return None


def ocr_available() -> bool:
    """Return True when both the Tesseract binary and pytesseract are usable."""
    if find_tesseract() is None:
        return False
    try:
        import pytesseract  # noqa: F401
    except Exception:
        return False
    return True


_HEIF_REGISTERED = False


def _register_heif() -> None:
    """Teach Pillow to open HEIC/HEIF photos when pillow-heif is installed."""
    global _HEIF_REGISTERED
    if _HEIF_REGISTERED:
        return
    _HEIF_REGISTERED = True
    try:
        import pillow_heif

        pillow_heif.register_heif_opener()
    except Exception:
        # Optional: HEIC images stay unsupported without it.
        pass


def load_image(image_bytes: bytes):
    """Open uploaded bytes as a Pillow image.

    Accepts every format Pillow can read (PNG, JPEG/JFIF, WEBP, GIF, BMP,
    TIFF, and HEIC/HEIF when pillow-heif is installed). Raises ``OcrError``
    with a friendly message for anything else.
    """
    if not image_bytes:
        raise OcrError("The uploaded image was empty.")

    from PIL import Image

    _register_heif()
    try:
        image = Image.open(io.BytesIO(image_bytes))
        image.load()
        return image
    except Exception as exc:
        raise OcrError(
            "That file could not be read as an image. Supported formats are "
            "PNG, JPG/JPEG, WEBP, GIF, BMP and TIFF (HEIC/HEIF with pillow-heif)."
        ) from exc


def extract_text(image_bytes: bytes) -> str:
    """Extract text from one image with Tesseract.

    Raises ``OcrUnavailableError`` when the OCR stack is missing and
    ``OcrError`` when the image cannot be read or yields no text.
    """
    if not image_bytes:
        raise OcrError("The uploaded image was empty.")
    if not ocr_available():
        raise OcrUnavailableError()

    import pytesseract

    engine = find_tesseract()
    inner = getattr(pytesseract, "pytesseract", None)
    if engine and inner is not None:
        inner.tesseract_cmd = engine

    image = load_image(image_bytes)
    try:
        # Tesseract is most reliable on plain RGB input (handles JPEG, PNG,
        # GIF, BMP, TIFF, WEBP and HEIC alike).
        text = pytesseract.image_to_string(image.convert("RGB"))
    except Exception as exc:
        raise OcrError("The image could not be processed.") from exc

    cleaned = "\n".join(line.strip() for line in str(text).splitlines() if line.strip())
    if not cleaned:
        raise OcrError()
    return cleaned
