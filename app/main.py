from fastapi import FastAPI, UploadFile, File, HTTPException
import traceback
from app.quality_check import QualityChecker
from app.ocr_engine import DocumentOCREngine
from app.face_extractor import FaceExtractor
from app.face_matcher import FaceMatcher

app = FastAPI(title="Smart ID Verification Engine", version="2.0.0")

# Load models once
quality_checker = QualityChecker()
ocr_engine = DocumentOCREngine(languages=['en'])
face_extractor = FaceExtractor()
face_matcher = FaceMatcher()


@app.post("/verify-id")
async def verify_id(file: UploadFile = File(...)):
    """Verifies ID card quality, extracts text fields, and detects card portrait."""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    try:
        image_bytes = await file.read()
        qc_result = quality_checker.inspect(image_bytes, is_selfie=False)

        if not bool(qc_result["passed"]):
            return {
                "status": "REJECTED",
                "reason": "Image failed quality checks (Blur / Glare / Low Light)",
                "quality_metrics": qc_result.get("metrics", {})
            }

        img_cv = qc_result["image_cv"]
        full_text, raw_results = ocr_engine.extract_text(img_cv)
        parsed_fields = ocr_engine.parse_fields(full_text, raw_results)
        _, face_found = face_extractor.extract_face(img_cv)

        has_id = bool(parsed_fields.get("id_number"))
        doc_type = str(parsed_fields.get("document_type", "UNKNOWN"))
        is_approved = bool(has_id and doc_type != "UNKNOWN")

        return {
            "status": "APPROVED" if is_approved else "MANUAL_REVIEW",
            "document_type": doc_type,
            "extracted_data": {
                "id_number": parsed_fields.get("id_number"),
                "dob": parsed_fields.get("dob"),
                "name": parsed_fields.get("name"),
                "father_name": parsed_fields.get("father_name")
            },
            "checks": {
                "quality_passed": True,
                "face_detected": bool(face_found),
                "id_pattern_valid": has_id
            },
            "raw_text_detected": str(full_text),
            "quality_metrics": qc_result.get("metrics", {})
        }

    except Exception as e:
        print("Server Exception:", traceback.format_exc())
        return {"status": "SERVER_ERROR", "error_detail": str(e)}


@app.post("/verify-and-match")
async def verify_and_match(id_card: UploadFile = File(...), selfie: UploadFile = File(...)):
    """1:1 Biometric Verification: Compares ID Card Face with Live Selfie."""
    try:
        id_bytes = await id_card.read()
        selfie_bytes = await selfie.read()

        qc_id = quality_checker.inspect(id_bytes, is_selfie=False)
        qc_selfie = quality_checker.inspect(selfie_bytes, is_selfie=True)

        if not bool(qc_id["passed"]):
            return {"status": "REJECTED", "reason": "ID Card failed quality check.", "id_card_quality": qc_id.get("metrics", {})}

        if not bool(qc_selfie["passed"]):
            return {"status": "REJECTED", "reason": "Selfie failed quality check.", "selfie_quality": qc_selfie.get("metrics", {})}

        # Extract Faces
        card_face, card_face_found = face_extractor.extract_face(qc_id["image_cv"])
        selfie_face, selfie_face_found = face_extractor.extract_face(qc_selfie["image_cv"])

        if not card_face_found:
            return {"status": "REJECTED", "reason": "No face found on ID card."}
        if not selfie_face_found:
            return {"status": "REJECTED", "reason": "No face detected in selfie image."}

        # Deep Feature Biometric Comparison
        match_result = face_matcher.compare_faces(card_face, selfie_face)

        # OCR Field Extraction
        full_text, raw_results = ocr_engine.extract_text(qc_id["image_cv"])
        parsed_fields = ocr_engine.parse_fields(full_text, raw_results)

        has_id = bool(parsed_fields.get("id_number"))
        is_verified = bool(match_result["is_match"] and has_id)

        return {
            "status": "VERIFIED" if is_verified else "REJECTED",
            "document_type": parsed_fields.get("document_type"),
            "extracted_data": {
                "name": parsed_fields.get("name"),
                "father_name": parsed_fields.get("father_name"),
                "id_number": parsed_fields.get("id_number"),
                "dob": parsed_fields.get("dob")
            },
            "biometric_verification": {
                "face_match_score": f"{match_result['match_score']}%",
                "cosine_similarity": match_result["cosine_similarity"],
                "is_same_person": match_result["is_match"],
                "confidence": match_result["confidence"]
            }
        }

    except Exception as e:
        print("Server Exception:", traceback.format_exc())
        return {"status": "SERVER_ERROR", "error_detail": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

# from fastapi import FastAPI, UploadFile, File, HTTPException
# import traceback
# from app.quality_check import QualityChecker
# from app.ocr_engine import DocumentOCREngine
# from app.face_extractor import FaceExtractor
# from app.face_matcher import FaceMatcher

# app = FastAPI(title="Smart ID Verification Engine - Phase 2", version="2.0.0")

# # Initialize modules once on startup
# quality_checker = QualityChecker()
# ocr_engine = DocumentOCREngine(languages=['en'])
# face_extractor = FaceExtractor()
# face_matcher = FaceMatcher()


# @app.post("/verify-id")
# async def verify_id(file: UploadFile = File(...)):
#     """Validates document quality, extracts text fields, and detects card portrait."""
#     if not file.content_type.startswith("image/"):
#         raise HTTPException(status_code=400, detail="File must be an image.")

#     try:
#         image_bytes = await file.read()

#         # 1. Quality Check (Card Mode)
#         qc_result = quality_checker.inspect(image_bytes, is_selfie=False)
#         if not bool(qc_result["passed"]):
#             return {
#                 "status": "REJECTED",
#                 "reason": "Image failed quality checks (Blur / Glare / Low Light)",
#                 "quality_metrics": qc_result.get("metrics", {})
#             }

#         img_cv = qc_result["image_cv"]

#         # 2. OCR Extraction & Parsing
#         full_text, raw_results = ocr_engine.extract_text(img_cv)
#         parsed_fields = ocr_engine.parse_fields(full_text, raw_results)

#         # 3. Face Detection
#         _, face_found = face_extractor.extract_face(img_cv)

#         # 4. Verification Logic
#         has_id = bool(parsed_fields.get("id_number"))
#         doc_type = str(parsed_fields.get("document_type", "UNKNOWN"))
#         is_approved = bool(has_id and doc_type != "UNKNOWN")

#         return {
#             "status": "APPROVED" if is_approved else "MANUAL_REVIEW",
#             "document_type": doc_type,
#             "extracted_data": {
#                 "id_number": parsed_fields.get("id_number"),
#                 "dob": parsed_fields.get("dob"),
#                 "name": parsed_fields.get("name"),
#                 "father_name": parsed_fields.get("father_name")
#             },
#             "checks": {
#                 "quality_passed": True,
#                 "face_detected": bool(face_found),
#                 "id_pattern_valid": has_id
#             },
#             "raw_text_detected": str(full_text),
#             "quality_metrics": qc_result.get("metrics", {})
#         }

#     except Exception as e:
#         print("Server Exception:", traceback.format_exc())
#         return {"status": "SERVER_ERROR", "error_detail": str(e)}


# @app.post("/verify-and-match")
# async def verify_and_match(id_card: UploadFile = File(...), selfie: UploadFile = File(...)):
#     """
#     Performs full verification:
#     1. Inspects ID Card & Live Selfie quality
#     2. Runs OCR on ID Card
#     3. Crops both faces & performs 1:1 Biometric matching
#     """
#     try:
#         # 1. Read files
#         id_bytes = await id_card.read()
#         selfie_bytes = await selfie.read()

#         # 2. Quality Checks (Card vs Selfie parameters)
#         qc_id = quality_checker.inspect(id_bytes, is_selfie=False)
#         qc_selfie = quality_checker.inspect(selfie_bytes, is_selfie=True)

#         if not bool(qc_id["passed"]):
#             return {
#                 "status": "REJECTED",
#                 "reason": "ID Card failed quality check.",
#                 "id_card_quality": qc_id.get("metrics", {})
#             }

#         if not bool(qc_selfie["passed"]):
#             return {
#                 "status": "REJECTED",
#                 "reason": "Selfie image failed quality check.",
#                 "selfie_quality": qc_selfie.get("metrics", {})
#             }

#         # 3. Extract Faces
#         card_face, card_face_found = face_extractor.extract_face(qc_id["image_cv"])
#         selfie_face, selfie_face_found = face_extractor.extract_face(qc_selfie["image_cv"])

#         if not card_face_found:
#             return {"status": "REJECTED", "reason": "No clear face portrait found on ID card."}

#         if not selfie_face_found:
#             return {"status": "REJECTED", "reason": "No human face detected in the selfie photo."}

#         # 4. 1:1 Biometric Face Match
#         match_result = face_matcher.compare_faces(card_face, selfie_face)

#         # 5. Extract OCR Data from Card
#         full_text, raw_results = ocr_engine.extract_text(qc_id["image_cv"])
#         parsed_fields = ocr_engine.parse_fields(full_text, raw_results)

#         has_id = bool(parsed_fields.get("id_number"))
#         is_verified = bool(match_result["is_match"] and has_id)

#         return {
#             "status": "VERIFIED" if is_verified else "REJECTED",
#             "document_type": parsed_fields.get("document_type"),
#             "extracted_data": {
#                 "name": parsed_fields.get("name"),
#                 "father_name": parsed_fields.get("father_name"),
#                 "id_number": parsed_fields.get("id_number"),
#                 "dob": parsed_fields.get("dob")
#             },
#             "biometric_verification": {
#                 "face_match_score": f"{match_result['match_score']}%",
#                 "is_same_person": match_result["is_match"],
#                 "confidence": match_result["confidence"]
#             },
#             "quality_audit": {
#                 "id_card_passed": True,
#                 "selfie_passed": True
#             }
#         }

#     except Exception as e:
#         print("Server Exception:", traceback.format_exc())
#         return {"status": "SERVER_ERROR", "error_detail": str(e)}


# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)