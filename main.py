from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from uuid import uuid4

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, ImageChops, ImageStat, UnidentifiedImageError

app = FastAPI(title="SIH Smart Identity Verification API")
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/tiff"}


def _save_upload(upload: UploadFile, contents: bytes) -> Path:
    """Save uploads under generated names so client filenames cannot escape uploads/."""
    suffix = Path(upload.filename or "upload.bin").suffix.lower()
    path = UPLOAD_DIR / f"{uuid4().hex}{suffix}"
    path.write_bytes(contents)
    return path


def _ela_score(image: Image.Image, image_format: str | None) -> float:
    """Estimate JPEG recompression inconsistency on a 0..100 scale."""
    if image_format != "JPEG":
        return 0.0

    with NamedTemporaryFile(suffix=".jpg") as temporary:
        image.convert("RGB").save(temporary.name, "JPEG", quality=90)
        recompressed = Image.open(temporary.name).convert("RGB")
        difference = ImageChops.difference(image.convert("RGB"), recompressed)
        mean_difference = ImageStat.Stat(difference).mean
    return min(100.0, round(float(np.mean(mean_difference)) * 8, 2))


def _analyze_document(path: Path, content_type: str | None) -> dict[str, Any]:
    """Run lightweight explainable image-forensics checks on a passport image."""
    if content_type not in ALLOWED_IMAGE_TYPES:
        return {
            "status": "unsupported",
            "tamper_score": None,
            "risk_level": "manual_review",
            "confidence": 0.0,
            "evidence": ["The uploaded document is not a supported passport image."],
        }

    try:
        with Image.open(path) as source:
            image = source.convert("RGB")
            metadata = dict(source.getexif())
            image_format = source.format or "unknown"
            width, height = image.size
    except (UnidentifiedImageError, OSError) as error:
        raise HTTPException(status_code=422, detail="document is not a readable image") from error

    evidence: list[str] = []
    signals: list[float] = []

    if width < 800 or height < 500:
        signals.append(30.0)
        evidence.append("Document resolution is low for reliable passport inspection.")

    ela_score = _ela_score(image, image_format)
    signals.append(ela_score)
    if ela_score >= 45:
        evidence.append("JPEG recompression differences are unusually concentrated in parts of the image.")

    software_tag = metadata.get(305)
    if software_tag:
        software = str(software_tag).lower()
        if any(tool in software for tool in ("photoshop", "gimp", "canva", "paint")):
            signals.append(35.0)
            evidence.append(f"Editing software metadata found: {software_tag}.")

    if not evidence:
        evidence.append("No strong tampering signal was found by the image-forensics checks.")

    tamper_score = min(100.0, round(max(signals), 2) if signals else 0.0)
    risk_level = "high" if tamper_score >= 60 else "review" if tamper_score >= 35 else "low"
    confidence = round(min(0.99, 0.55 + min(width * height / 8_000_000, 0.35)), 2)
    return {
        "status": "analyzed",
        "tamper_score": tamper_score,
        "risk_level": risk_level,
        "confidence": confidence,
        "image": {"format": image_format, "width": width, "height": height},
        "signals": {"ela_score": ela_score, "metadata_fields": len(metadata)},
        "evidence": evidence,
    }


@app.get("/")
def home():
    return {
        "message": "SIH Smart Identity Verification Backend is running",
        "endpoint": "POST /verify",
    }


@app.post("/verify")
async def verify(
    document: UploadFile = File(...),
    face_image: UploadFile = File(...)
):
    document_contents = await document.read()
    face_image_contents = await face_image.read()
    if len(document_contents) > MAX_UPLOAD_BYTES or len(face_image_contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="each upload must be 10 MB or smaller")

    document_path = _save_upload(document, document_contents)
    face_image_path = _save_upload(face_image, face_image_contents)
    tampering = _analyze_document(document_path, document.content_type)

    return {
        "status": "analyzed",
        "verification_id": uuid4().hex,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "document_filename": document.filename,
        "face_image_filename": face_image.filename,
        "document_saved": document_path.name,
        "face_image_saved": face_image_path.name,
        "ocr": "pending",
        "face_verification": "pending",
        "tampering_detection": tampering,
    }
