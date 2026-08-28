import cv2
import pytesseract
import pymupdf
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
def extract_text(file_path):
    file_path = str(file_path)
    # PDF
    if file_path.lower().endswith(".pdf"):
        pdf = pymupdf.open(file_path)
        text = ""
        for page in pdf:
            text += page.get_text()
        pdf.close()
        return text
    # Image
    image = cv2.imread(file_path)
    if image is None:
        raise ValueError("Could not read the image file.")
    text = pytesseract.image_to_string(image)
    return text