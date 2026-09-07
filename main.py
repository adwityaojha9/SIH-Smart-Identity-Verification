from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from ocr.ocr import process_document
from face.face_verification import compare_faces
app = FastAPI(
    title="Smart Border Identity Verification API"
)
# --------------------------------------------------
# CORS
# --------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# --------------------------------------------------
# UPLOAD DIRECTORY
# --------------------------------------------------
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
# --------------------------------------------------
# HOME
# --------------------------------------------------
@app.get("/")
def home():
    return {
        "status": "success",
        "message": "Smart Border Identity Verification API is running"
    }
# --------------------------------------------------
# VERIFY
# --------------------------------------------------
@app.post("/verify")
async def verify(
    document: UploadFile = File(...),
    face_image: UploadFile = File(...)
):
    try:
        # --------------------------------------------------
        # SAVE DOCUMENT
        # --------------------------------------------------
        document_path = UPLOAD_DIR / Path(document.filename).name
        document_contents = await document.read()
        with open(document_path, "wb") as file:
            file.write(document_contents)
        # --------------------------------------------------
        # SAVE FACE IMAGE
        # --------------------------------------------------
        face_image_path = UPLOAD_DIR / Path(face_image.filename).name
        face_image_contents = await face_image.read()
        with open(face_image_path, "wb") as file:
            file.write(face_image_contents)
        # --------------------------------------------------
        # OCR
        # --------------------------------------------------
        ocr_result = process_document(document_path)
        # --------------------------------------------------
        # FACE VERIFICATION
        # --------------------------------------------------
        face_result = compare_faces(
            document_path,
            face_image_path
        )
        # --------------------------------------------------
        # FINAL RESPONSE
        # --------------------------------------------------
        return {
            "status": "success",
            "document": {
                "filename": document.filename,
                "saved_path": str(document_path)
            },
            "face_image": {
                "filename": face_image.filename,
                "saved_path": str(face_image_path)
            },
            "ocr": ocr_result,
            "face_verification": {
                "match": bool(face_result["match"]),
                "similarity": float(face_result["similarity"])
            },
            "tampering_detection": {
                "status": "pending"
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )