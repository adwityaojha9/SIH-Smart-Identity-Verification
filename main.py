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

    document_contents = await document.read()
    face_image_contents = await face_image.read()

    with open(document_path, "wb") as file:
        file.write(document_contents)

    with open(face_image_path, "wb") as file:
        file.write(face_image_contents)

    return {
        "status": "received",
        "document_filename": document.filename,
        "face_image_filename": face_image.filename,
        "document_saved": str(document_path),
        "face_image_saved": str(face_image_path),
        "ocr": "pending",
        "face_verification": "pending",
        "tampering_detection": "pending"
    }