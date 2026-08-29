import cv2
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
    (320, 320),
    0.9,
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
def get_face_feature(image_path):

    image = cv2.imread(str(image_path))

    if image is None:
        raise ValueError(f"Could not read image: {image_path}")

    height, width = image.shape[:2]

    detector.setInputSize((width, height))

    _, faces = detector.detect(image)

    if faces is None or len(faces) == 0:
        raise ValueError("No face detected in the image.")
    # Use the first detected face
    face = faces[0]
    # Align the face
    aligned_face = recognizer.alignCrop(image, face)
    # Extract facial feature
    feature = recognizer.feature(aligned_face)
    return feature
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
    threshold = 0.363
    is_match = cosine_score >= threshold
    return {
        "match": bool(is_match),
        "confidence": float(cosine_score)
    }