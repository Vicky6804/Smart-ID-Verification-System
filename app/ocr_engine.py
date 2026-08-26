import re
import cv2
import numpy as np
import easyocr


class DocumentOCREngine:
    def __init__(self, languages=['en']):
        # Initialize EasyOCR reader (loads model into memory)
        self.reader = easyocr.Reader(languages, gpu=False)

    def preprocess_for_ocr(self, img: np.ndarray) -> np.ndarray:
        """Grayscale, noise removal, and adaptive thresholding for clear text."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Denoise
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        # Adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        return thresh

    def extract_text(self, img: np.ndarray):
        """Runs OCR and returns list of detected text boxes with confidence."""
        if img is None:
            return "", []
        try:
            rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = self.reader.readtext(rgb_img)
            extracted_lines = [res[1] for res in results if res[2] > 0.2]
            full_text = " ".join(extracted_lines)
            return full_text, results
        except Exception as e:
            print(f"OCR Extraction Error: {e}")
            return "", []

    def disambiguate_pan(self, candidate: str) -> str:
        """Fixes OCR character confusion for the strict 5-Letter + 4-Digit + 1-Letter PAN format."""
        if len(candidate) != 10:
            return candidate

        char_to_num = {
            'O': '0', 'D': '0', 'I': '1', 'L': '1',
            'Z': '2', 'S': '5', 'B': '8', 'G': '6'
        }
        num_to_char = {
            '0': 'O', '1': 'I', '2': 'Z', '5': 'S',
            '8': 'B', '6': 'G'
        }

        cand = list(candidate.upper())

        # First 5 characters must be Letters
        for i in range(5):
            if cand[i] in num_to_char:
                cand[i] = num_to_char[cand[i]]

        # Middle 4 characters (index 5 to 8) must be Digits
        for i in range(5, 9):
            if cand[i] in char_to_num:
                cand[i] = char_to_num[cand[i]]

        # Last character must be a Letter
        if cand[9] in num_to_char:
            cand[9] = num_to_char[cand[9]]

        return "".join(cand)

    def parse_fields(self, full_text: str) -> dict:
        """Parses document type, ID number, and date of birth from raw text."""
        data = {
            "document_type": "UNKNOWN",
            "id_number": None,
            "dob": None,
            "name": None,
            "raw_text": full_text
        }

        # 1. Look for 10-character candidates and apply disambiguation
        tokens = re.findall(r'[A-Za-z0-9]{10}', full_text)
        for tok in tokens:
            fixed_tok = self.disambiguate_pan(tok)
            if re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', fixed_tok):
                data["id_number"] = fixed_tok
                data["document_type"] = "PAN_CARD"
                break

        # Fallback keyword check for document classification
        upper_text = full_text.upper()
        if "INCOME TAX" in upper_text or "GOVT. OF INDIA" in upper_text or "PERMANENT ACCOUNT" in upper_text:
            data["document_type"] = "PAN_CARD"
        elif "UNIQUE IDENTIFICATION" in upper_text or "AADHAAR" in upper_text:
            data["document_type"] = "AADHAAR_CARD"

        # Aadhaar ID check (12 digits) if not already a PAN
        if data["document_type"] == "AADHAAR_CARD":
            aadhaar_match = re.search(r'\b\d{4}\s?\d{4}\s?\d{4}\b', full_text)
            if aadhaar_match:
                data["id_number"] = aadhaar_match.group(0).replace(" ", "")

        # 2. Extract DOB (Formats like DD/MM/YYYY or DD-MM-YYYY)
        dob_pattern = r'\b(0[1-9]|[12][0-9]|3[01])[\/\-\.](0[1-9]|1[012])[\/\-\.](19|20)\d\d\b'
        dob_match = re.search(dob_pattern, full_text)
        if dob_match:
            data["dob"] = dob_match.group(0)

        return data