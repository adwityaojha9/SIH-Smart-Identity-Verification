import cv2
import pytesseract
def extract_text(image_path):
    pytesseract.pytesseract.tesseract_cmd = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError("Could not read the image file.")
    text = pytesseract.image_to_string(image)
    return text