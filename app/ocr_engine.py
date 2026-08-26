import re
import cv2
import numpy as np
import easyocr


class DocumentOCREngine:
    def __init__(self, languages=['en']):
        self.reader = easyocr.Reader(languages, gpu=False)

    def extract_text(self, img: np.ndarray):
        if img is None:
            return "", []
        try:
            rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = self.reader.readtext(rgb_img)
            extracted_lines = [res[1] for res in results if res[2] > 0.25]
            full_text = " ".join(extracted_lines)
            return full_text, results
        except Exception as e:
            print(f"OCR Error: {e}")
            return "", []

    def disambiguate_pan(self, candidate: str) -> str:
        if len(candidate) != 10:
            return candidate

        char_to_num = {'O': '0', 'D': '0', 'I': '1', 'L': '1', 'Z': '2', 'S': '5', 'B': '8', 'G': '6'}
        num_to_char = {'0': 'O', '1': 'I', '2': 'Z', '5': 'S', '8': 'B', '6': 'G'}

        cand = list(candidate.upper())
        for i in range(5):
            if cand[i] in num_to_char:
                cand[i] = num_to_char[cand[i]]
        for i in range(5, 9):
            if cand[i] in char_to_num:
                cand[i] = char_to_num[cand[i]]
        if cand[9] in num_to_char:
            cand[9] = num_to_char[cand[9]]

        return "".join(cand)

    def extract_names_pan(self, lines: list) -> tuple[str | None, str | None]:
        """Extracts strictly ALL-CAPS valid names, filtering noise/watermarks."""
        ignore_words = {
            "INCOME", "TAX", "DEPARTMENT", "GOVT", "INDIA", "PERMANENT", 
            "ACCOUNT", "NUMBER", "SIGNATURE", "CARD", "HRT", "FATHER", "NAME"
        }
        valid_candidates = []
        for line in lines:
            # Strip non-alphabet characters
            clean = re.sub(r'[^A-Z\s]', '', line.strip())
            words = clean.split()
            
            # Legitimate PAN names are uppercase, length > 3, and not system keywords
            if len(clean) >= 4 and not any(w in ignore_words for w in words):
                # Ensure it's not a single random character artifact
                if all(len(w) >= 2 for w in words):
                    valid_candidates.append(clean)

        name = valid_candidates[0] if len(valid_candidates) > 0 else None
        father_name = valid_candidates[1] if len(valid_candidates) > 1 else None
        return name, father_name

    def parse_fields(self, full_text: str, ocr_results: list = None) -> dict:
        data = {
            "document_type": "UNKNOWN",
            "id_number": None,
            "dob": None,
            "name": None,
            "father_name": None,
            "raw_text": full_text
        }

        # 1. PAN Pattern & Disambiguation
        tokens = re.findall(r'[A-Za-z0-9]{10}', full_text)
        for tok in tokens:
            fixed_tok = self.disambiguate_pan(tok)
            if re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', fixed_tok):
                data["id_number"] = fixed_tok
                data["document_type"] = "PAN_CARD"
                break

        upper = full_text.upper()
        if "INCOME TAX" in upper or "GOVT. OF INDIA" in upper or "PERMANENT ACCOUNT" in upper:
            data["document_type"] = "PAN_CARD"
        elif "UNIQUE IDENTIFICATION" in upper or "AADHAAR" in upper:
            data["document_type"] = "AADHAAR_CARD"

        if data["document_type"] == "AADHAAR_CARD":
            aadhaar_match = re.search(r'\b\d{4}\s?\d{4}\s?\d{4}\b', full_text)
            if aadhaar_match:
                data["id_number"] = aadhaar_match.group(0).replace(" ", "")

        # 2. Extract DOB
        dob_match = re.search(r'\b(0[1-9]|[12][0-9]|3[01])[\/\-\.](0[1-9]|1[012])[\/\-\.](19|20)\d\d\b', full_text)
        if dob_match:
            data["dob"] = dob_match.group(0)

        # 3. Extract Name & Father's Name
        if ocr_results:
            lines = [res[1] for res in ocr_results if res[2] > 0.3]
            name, father_name = self.extract_names_pan(lines)
            data["name"] = name
            data["father_name"] = father_name

        return data

# import re
# import cv2
# import numpy as np
# import easyocr


# class DocumentOCREngine:
#     def __init__(self, languages=['en']):
#         self.reader = easyocr.Reader(languages, gpu=False)

#     def extract_text(self, img: np.ndarray):
#         if img is None:
#             return "", []
#         try:
#             rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
#             results = self.reader.readtext(rgb_img)
#             # Filter low confidence OCR results
#             extracted_lines = [res[1] for res in results if res[2] > 0.2]
#             full_text = " ".join(extracted_lines)
#             return full_text, results
#         except Exception as e:
#             print(f"OCR Extraction Error: {e}")
#             return "", []

#     def disambiguate_pan(self, candidate: str) -> str:
#         """Fixes OCR character confusion for the strict 5-Letter + 4-Digit + 1-Letter PAN format."""
#         if len(candidate) != 10:
#             return candidate

#         char_to_num = {
#             'O': '0', 'D': '0', 'I': '1', 'L': '1',
#             'Z': '2', 'S': '5', 'B': '8', 'G': '6'
#         }
#         num_to_char = {
#             '0': 'O', '1': 'I', '2': 'Z', '5': 'S',
#             '8': 'B', '6': 'G'
#         }

#         cand = list(candidate.upper())
#         for i in range(5):
#             if cand[i] in num_to_char:
#                 cand[i] = num_to_char[cand[i]]
#         for i in range(5, 9):
#             if cand[i] in char_to_num:
#                 cand[i] = char_to_num[cand[i]]
#         if cand[9] in num_to_char:
#             cand[9] = num_to_char[cand[9]]

#         return "".join(cand)

#     def extract_names_pan(self, lines: list) -> tuple[str | None, str | None]:
#         """Extracts Name and Father's Name based on line position and keywords."""
#         ignore_keywords = [
#             "INCOME", "TAX", "DEPARTMENT", "GOVT", "INDIA", 
#             "PERMANENT", "ACCOUNT", "NUMBER", "SIGNATURE", "CARD", "HRT"
#         ]
#         clean_lines = []
#         for line in lines:
#             cleaned = re.sub(r'[^A-Za-z\s]', '', line).strip()
#             # Ignore short words and system headers
#             if len(cleaned) > 2 and not any(kw in cleaned.upper() for kw in ignore_keywords):
#                 clean_lines.append(cleaned)

#         name = clean_lines[0] if len(clean_lines) > 0 else None
#         father_name = clean_lines[1] if len(clean_lines) > 1 else None
#         return name, father_name

#     def parse_fields(self, full_text: str, ocr_results: list = None) -> dict:
#         data = {
#             "document_type": "UNKNOWN",
#             "id_number": None,
#             "dob": None,
#             "name": None,
#             "father_name": None,
#             "raw_text": full_text
#         }

#         # 1. PAN Identification & Disambiguation
#         tokens = re.findall(r'[A-Za-z0-9]{10}', full_text)
#         for tok in tokens:
#             fixed_tok = self.disambiguate_pan(tok)
#             if re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', fixed_tok):
#                 data["id_number"] = fixed_tok
#                 data["document_type"] = "PAN_CARD"
#                 break

#         upper_text = full_text.upper()
#         if "INCOME TAX" in upper_text or "GOVT. OF INDIA" in upper_text or "PERMANENT ACCOUNT" in upper_text:
#             data["document_type"] = "PAN_CARD"
#         elif "UNIQUE IDENTIFICATION" in upper_text or "AADHAAR" in upper_text:
#             data["document_type"] = "AADHAAR_CARD"

#         # Aadhaar 12-digit format
#         if data["document_type"] == "AADHAAR_CARD":
#             aadhaar_match = re.search(r'\b\d{4}\s?\d{4}\s?\d{4}\b', full_text)
#             if aadhaar_match:
#                 data["id_number"] = aadhaar_match.group(0).replace(" ", "")

#         # 2. Extract DOB
#         dob_match = re.search(r'\b(0[1-9]|[12][0-9]|3[01])[\/\-\.](0[1-9]|1[012])[\/\-\.](19|20)\d\d\b', full_text)
#         if dob_match:
#             data["dob"] = dob_match.group(0)

#         # 3. Extract Name & Father's Name if PAN Card
#         if data["document_type"] == "PAN_CARD" and ocr_results:
#             lines = [res[1] for res in ocr_results]
#             name, father_name = self.extract_names_pan(lines)
#             data["name"] = name
#             data["father_name"] = father_name

#         return data