import cv2
import fitz 
import numpy as np
from pathlib import Path
# --------------------------------------------------
# MODEL PATHS
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DETECTION_MODEL = BASE_DIR / "models" / "face_detection_yunet_2023mar.onnx"
RECOGNITION_MODEL = BASE_DIR / "models" / "face_recognition_sface_2021dec.onnx"
# --------------------------------------------------
# LOAD MODELS
# --------------------------------------------------
detector = cv2.FaceDetectorYN.create(
    str(DETECTION_MODEL),
    "",
    (640, 640),
    0.6,
    0.3,
    5000
)
recognizer = cv2.FaceRecognizerSF.create(
    str(RECOGNITION_MODEL),
    ""
)
# --------------------------------------------------
# GET FACE FEATURE
# --------------------------------------------------
def pdf_to_images(pdf_path):
    pdf = fitz.open(pdf_path)

    images = []

    for page in pdf:
        pix = page.get_pixmap(
            matrix=fitz.Matrix(2, 2),
            alpha=False
        )

        image = np.frombuffer(
            pix.samples,
            dtype=np.uint8
        )

        image = image.reshape(
            pix.height,
            pix.width,
            pix.n
        )

        image = cv2.cvtColor(
            image,
            cv2.COLOR_RGB2BGR
        )

        images.append(image)

    pdf.close()

    return images
def get_face_feature(image_path):

    image_path = str(image_path)

    # PDF → convert all pages to images
    if image_path.lower().endswith(".pdf"):
        images = pdf_to_images(image_path)

    # JPG / JPEG / PNG → read directly
    else:
        image = cv2.imread(image_path)

        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        images = [image]

    # Check every image/page for a face
    for image in images:

        if image is None:
            continue

        height, width = image.shape[:2]

        detector.setInputSize((width, height))

        _, faces = detector.detect(image)

        if faces is None or len(faces) == 0:
            continue

        # Use the first detected face
        face = faces[0]

        # Align the face
        aligned_face = recognizer.alignCrop(image, face)

        # Extract facial feature
        feature = recognizer.feature(aligned_face)

        return feature

    raise ValueError("No face detected in the image or PDF.")
# --------------------------------------------------
# COMPARE TWO FACES
# --------------------------------------------------
def compare_faces(image1_path, image2_path):
    feature1 = get_face_feature(image1_path)
    feature2 = get_face_feature(image2_path)
    cosine_score = recognizer.match(
        feature1,
        feature2,
        cv2.FaceRecognizerSF_FR_COSINE
    )
    # Initial SFace cosine threshold
    threshold = 0.500
    is_match = cosine_score >= threshold
    return {
        "match": bool(is_match),
        "similarity": float(cosine_score)
    }