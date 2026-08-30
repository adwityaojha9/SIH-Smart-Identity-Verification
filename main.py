from database import get_connection
from ocr.ocr import extract_text
from face.face_verification import compare_faces
from pathlib import Path
from fastapi import FastAPI, UploadFile, File
app = FastAPI(title="SIH Smart Identity Verification API")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
@app.get("/")
def home():
    return {
        "message": "SIH Smart Identity Verification Backend is running"
    }
@app.post("/verify")
async def verify(
    document: UploadFile = File(...),
    face_image: UploadFile = File(...)
):
    document_path = UPLOAD_DIR / document.filename
    face_image_path = UPLOAD_DIR / face_image.filename

    # Read uploaded files
    document_contents = await document.read()
    face_image_contents = await face_image.read()

    # Save uploaded files
    with open(document_path, "wb") as file:
        file.write(document_contents)

    with open(face_image_path, "wb") as file:
        file.write(face_image_contents)
    # ---------------- OCR ----------------

    ocr_text = None

    if document.filename.lower().endswith(
        (".jpg", ".jpeg", ".png", ".pdf")
    ):
        ocr_text = extract_text(str(document_path))

    # ---------------- FACE VERIFICATION ----------------

    face_verification = None

    # Face verification currently works with image files
    if document.filename.lower().endswith(
        (".jpg", ".jpeg", ".png", ".pdf")
    ):
        face_verification = compare_faces(
            str(document_path),
            str(face_image_path)
        )

    # ---------------- TAMPERING ----------------

    tampering_detection = "pending"
    # ---------------- DATABASE ----------------

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO verification_records (
            document_filename,
            face_image_filename,
            ocr_text,
            face_match,
            face_confidence,
            tampering_status
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            document.filename,
            face_image.filename,
            ocr_text,
            face_verification["match"] if face_verification else None,
            face_verification["similarity"] if face_verification else None,
            tampering_detection
        )
    )

    connection.commit()

    cursor.close()
    connection.close()

    # ---------------- RESPONSE ----------------

    return {
        "status": "received",
        "document_filename": document.filename,
        "face_image_filename": face_image.filename,
        "document_saved": str(document_path),
        "face_image_saved": str(face_image_path),
        "ocr": ocr_text,
        "face_verification": face_verification,
        "tampering_detection": tampering_detection
    }