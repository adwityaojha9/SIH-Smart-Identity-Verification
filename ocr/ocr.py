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
    # --------------------------------------------------
    # DATE OF BIRTH
    # --------------------------------------------------
    date_pattern = r"\b\d{2}[/-]\d{2}[/-]\d{4}\b"
    for line in lines:
        match = re.search(date_pattern, line)
        if match:
            date_value = match.group()
            try:
                for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
                    try:
                        datetime.strptime(date_value, fmt)
                        fields["date_of_birth"] = date_value
                        break
                    except ValueError:
                        continue
                if fields["date_of_birth"]:
                    break
            except ValueError:
                pass
    # --------------------------------------------------
    # GENDER
    # --------------------------------------------------
    for line in lines:
        upper_line = line.upper()
        if re.search(r"\b(MALE|FEMALE)\b", upper_line):
            if "FEMALE" in upper_line:
                fields["gender"] = "FEMALE"
            else:
                fields["gender"] = "MALE"
            break
        # Passport-style single-letter gender
        if re.search(r"\b[MF]\b", upper_line):
            match = re.search(r"\b([MF])\b", upper_line)
            if match:
                fields["gender"] = match.group(1)
                break
    # --------------------------------------------------
    # LABELLED NAME
    # --------------------------------------------------
    for line in lines:
        match = re.search(
            r"^\s*name\s*[:\-]?\s*(.+)$",
            line,
            flags=re.IGNORECASE
        )
        if match:
            value = match.group(1).strip()

            if len(value.split()) >= 1:
                fields["name"] = value
                break
    # --------------------------------------------------
    # LABELLED NATIONALITY
    # --------------------------------------------------
    for line in lines:
        match = re.search(
            r"^\s*nationality\s*[:\-]?\s*(.+)$",
            line,
            flags=re.IGNORECASE
        )
        if match:
            fields["nationality"] = match.group(1).strip()
            break
    # --------------------------------------------------
    # LABELLED ADDRESS
    # --------------------------------------------------
    for line in lines:
        match = re.search(
            r"^\s*address\s*[:\-]?\s*(.+)$",
            line,
            flags=re.IGNORECASE
        )
        if match:
            fields["address"] = match.group(1).strip()
            break
    # --------------------------------------------------
    # PHONE NUMBER
    # --------------------------------------------------
    for line in lines:
        match = re.search(
            r"(?:phone|phone number|mobile)\s*[:\-]?\s*([\d\s+\-]+)",
            line,
            flags=re.IGNORECASE
        )
        if match:
            digits = re.sub(r"\D", "", match.group(1))
            if len(digits) == 10:
                fields["phone_number"] = digits
                break
    # --------------------------------------------------
    # PASSPORT-STYLE FALLBACK
    # --------------------------------------------------
    if fields["name"] is None:
        # Look for lines immediately before the DOB.
        dob_index = None
        for i, line in enumerate(lines):
            if fields["date_of_birth"] and fields["date_of_birth"] in line:
                dob_index = i
                break
        if dob_index is not None:
            possible_names = []
            for i in range(max(0, dob_index - 3), dob_index):
                candidate = lines[i].strip()
                # Ignore numbers, locations and obvious OCR junk
                if (
                    candidate.isalpha()
                    and 2 <= len(candidate) <= 30
                    and candidate.upper() not in {
                        "MALE",
                        "FEMALE"
                    }
                ):
                    possible_names.append(candidate)
            if possible_names:
                # Passport OCR commonly separates surname/given name.
                fields["name"] = " ".join(possible_names)
    # --------------------------------------------------
    # PASSPORT-STYLE ADDRESS FALLBACK
    # --------------------------------------------------
    if fields["address"] is None:
        address_parts = []
        for line in lines:
            upper_line = line.upper()
            # Location-like OCR lines
            if (
                "," in line
                and len(line) > 5
                and not re.search(date_pattern, line)
                and not re.search(r"\b(MALE|FEMALE|[MF])\b", upper_line)
            ):
                address_parts.append(line)
        if address_parts:
            fields["address"] = ", ".join(address_parts)
    return fields
def process_document(file_path):

    text = extract_text(file_path)
    fields = extract_fields(text)

    return {
        "text": text,
        "fields": fields
    }