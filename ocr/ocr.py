import cv2
import pytesseract
import pymupdf
import numpy as np
import re
from pathlib import Path
from datetime import datetime
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
def pdf_to_images(pdf_path):
    # ==================================================
    # Convert PDF pages into OpenCV images.
    # Used when the PDF does not contain selectable text.
    # ===================================================
    pdf = pymupdf.open(pdf_path)
    images = []
    for page in pdf:
        pix = page.get_pixmap(
            matrix=pymupdf.Matrix(2, 2),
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
        if pix.n == 4:
            image = cv2.cvtColor(
                image,
                cv2.COLOR_RGBA2BGR
            )
        else:
            image = cv2.cvtColor(
                image,
                cv2.COLOR_RGB2BGR
            )
        images.append(image)
    pdf.close()
    return images
def ocr_image(image):
    # ===========================================
    # Extract text from an image using Tesseract.
    # ============================================
    # Try original image first
    text = pytesseract.image_to_string(
        image
    ).strip()
    if text:
        return text
    # Try grayscale
    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )
    text = pytesseract.image_to_string(
        gray
    ).strip()
    if text:
        return text
    # Try thresholding
    _, threshold = cv2.threshold(
        gray,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )
    text = pytesseract.image_to_string(
        threshold
    ).strip()
    return text
def extract_text(file_path):
    # =================================================
    # Extract text from an image or PDF.For PDFs:
    # 1. Try direct PDF text extraction.
    # 2. If no text exists, perform OCR on PDF pages.
    # ==================================================
    file_path = Path(file_path)
    if not file_path.exists():
        raise ValueError(
            f"File does not exist: {file_path}"
        )
    extension = file_path.suffix.lower()
    # =========================
    # PDF
    # =========================
    if extension == ".pdf":
        pdf = pymupdf.open(str(file_path))
        text = ""
        for page in pdf:
            text += page.get_text()
        pdf.close()
        text = text.strip()
        # If PDF already contains selectable text,
        # return it directly.
        if text:
            return text
        # Otherwise it is probably a scanned/image PDF.
        images = pdf_to_images(
            str(file_path)
        )
        all_text = []
        for image in images:
            page_text = ocr_image(image)
            if page_text:
                all_text.append(page_text)
        return "\n".join(all_text).strip()
    # =========================
    # IMAGE
    # =========================
    image = cv2.imread(
        str(file_path)
    )
    if image is None:
        raise ValueError(
            f"Could not read image file: {file_path}"
        )
    return ocr_image(image)
def extract_fields(text):
    # Extract common identity fields.
    fields = {
        "name": None,
        "date_of_birth": None,
        "gender": None,
        "nationality": None,
        "address": None,
        "phone_number": None
    }
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]
    for line in lines:
        lower_line = line.lower()
        # =========================
        # NAME
        # =========================
        if lower_line.startswith("name"):
            value = re.sub(
                r"^name\s*[:\-]?\s*",
                "",
                line,
                flags=re.IGNORECASE
            ).strip()
            if len(value.split()) >= 2:
                fields["name"] = value
        # =========================
        # DATE OF BIRTH
        # =========================
        elif (
            lower_line.startswith("date of birth")
            or lower_line.startswith("dob")
        ):
            value = re.sub(
                r"^(date of birth|dob)\s*[:\-]?\s*",
                "",
                line,
                flags=re.IGNORECASE
            ).strip()
            date_formats = [
                "%d/%m/%Y",
                "%d-%m-%Y",
                "%d/%m/%y",
                "%d-%m-%y"
            ]
            for date_format in date_formats:
                try:
                    datetime.strptime(
                        value,
                        date_format
                    )
                    fields["date_of_birth"] = value
                    break
                except ValueError:
                    continue
        # =========================
        # GENDER
        # =========================
        elif lower_line.startswith("gender"):
            value = re.sub(
                r"^gender\s*[:\-]?\s*",
                "",
                line,
                flags=re.IGNORECASE
            ).strip()
            if value.lower() in [
                "male",
                "female"
            ]:
                fields["gender"] = value
        # =========================
        # NATIONALITY
        # =========================
        elif lower_line.startswith("nationality"):
            value = re.sub(
                r"^nationality\s*[:\-]?\s*",
                "",
                line,
                flags=re.IGNORECASE
            ).strip()
            if value.replace(" ", "").isalpha():
                fields["nationality"] = value
        # =========================
        # ADDRESS
        # =========================
        elif lower_line.startswith("address"):
            value = re.sub(
                r"^address\s*[:\-]?\s*",
                "",
                line,
                flags=re.IGNORECASE
            ).strip()
            if value:
                fields["address"] = value
        # =========================
        # PHONE
        # =========================
        elif (
            lower_line.startswith("phone")
            or lower_line.startswith("mobile")
        ):
            value = re.sub(
                r"^(phone number|phone|mobile)\s*[:\-]?\s*",
                "",
                line,
                flags=re.IGNORECASE
            ).strip()
            digits = re.sub(
                r"\D",
                "",
                value
            )
            if len(digits) == 10:
                fields["phone_number"] = digits
    return fields
def process_document(file_path):
    # Complete OCR pipeline.Returns: raw OCR text structured identity fields  
    text = extract_text(file_path)
    fields = extract_fields(text)
    return {
        "text": text,
        "fields": fields
    }