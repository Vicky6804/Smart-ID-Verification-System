from fastapi import FastAPI, UploadFile, File, HTTPException
import traceback
from app.quality_check import QualityChecker
from app.ocr_engine import DocumentOCREngine
from app.face_matcher import FaceMatcher
# from app.document_detector import DocumentDetector
from app.document_classifier import DocumentClassifier
from app.document_parser import DocumentParser

app = FastAPI(title="Smart ID Verification Engine", version="3.0.0")

# Load models into memory
quality_checker = QualityChecker()
ocr_engine = DocumentOCREngine()#languages=['en']
face_matcher = FaceMatcher()
# document_detector=DocumentDetector("models/document_detect.pt")
document_classifier = DocumentClassifier("models/best_document_classifier.pth")
document_parser=DocumentParser()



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
        # detection=document_detector.detect(img_cv)

        # if not detection["detected"]:
        #     return {
        #         "status":"REJECTED",
        #         "reason":"No documents detected"
        #     }

        # document_img=detection["crop"]
        document_img=img_cv

        classification = document_classifier.classify(document_img)

        doc_type = classification["document_type"]

        full_text, raw_results = ocr_engine.extract_text(document_img)
        parsed_fields = document_parser.parse(doc_type,full_text,raw_results)
        
        # Check face via MTCNN
        face_tensor, _ = face_matcher.extract_aligned_face(img_cv)

        has_id = bool(parsed_fields.get("id_number"))
        doc_type = str(parsed_fields.get("document_type", "UNKNOWN"))
        is_approved = bool(has_id and doc_type != "UNKNOWN")

        return {
            "status": "APPROVED" if is_approved else "MANUAL_REVIEW",
            "document_classification": {
            "type": doc_type,
            "confidence": classification["confidence"],
            "probabilities": classification["probabilities"]
            },
            "extracted_data": parsed_fields,
            "quality metrics":qc_result["metrics"],
            "raw_text_detected": str(full_text),
            
        }

    except Exception as e:
        print("Server Exception:", traceback.format_exc())
        return {"status": "SERVER_ERROR", "error_detail": str(e)}


@app.post("/verify-and-match")
async def verify_and_match(id_card: UploadFile = File(...), selfie: UploadFile = File(...)):
    """1:1 Biometric Verification: Compares ID Card with Live Selfie using MTCNN + FaceNet."""
    try:
        id_bytes = await id_card.read()
        selfie_bytes = await selfie.read()

        qc_id = quality_checker.inspect(id_bytes, is_selfie=False)
        qc_selfie = quality_checker.inspect(selfie_bytes, is_selfie=True)
        document_img=qc_id["image_cv"]

        classification = document_classifier.classify(document_img)
        doc_type = classification["document_type"]

        if not bool(qc_id["passed"]):
            return {"status": "REJECTED", "reason": "ID Card failed quality check.", "id_card_quality": qc_id.get("metrics", {})}

        if not bool(qc_selfie["passed"]):
            return {"status": "REJECTED", "reason": "Selfie failed quality check.", "selfie_quality": qc_selfie.get("metrics", {})}

        # 1. Deep Biometric Comparison
        match_result = face_matcher.compare_faces(qc_id["image_cv"], qc_selfie["image_cv"])
        if not match_result["is_match"]:
            return {
                "status": "REJECTED",
                "reason": "Biometric face match failed (Face mismatch).",
                "biometric_verification": {
                    "face_match_score": match_result["match_score"],
                    "cosine_similarity": match_result["cosine_similarity"],
                    "is_same_person": False,
                    "confidence": match_result["confidence"]
                }
            }

        # 2. OCR Field Extraction
        full_text, extracted = ocr_engine.extract_text(qc_id["image_cv"])
        parsed_fields = document_parser.parse(doc_type,full_text,extracted)

        has_id = bool(parsed_fields.get("id_number"))

        return {
            "status": "VERIFIED" if has_id else "MANUAL_REVIEW",
            "document_type": parsed_fields.get("document_type"),
            "extracted_data": {
                "name": parsed_fields.get("name"),
                "father_name": parsed_fields.get("father_name"),
                "id_number": parsed_fields.get("id_number"),
                "dob": parsed_fields.get("dob")
            },
            "biometric_verification": {
                "face_match_score": match_result["match_score"],
                "cosine_similarity": match_result["cosine_similarity"],
                "is_same_person": True,
                "confidence": match_result["confidence"]
            }
        }

    except Exception as e:
        print("Server Exception:", traceback.format_exc())
        return {"status": "SERVER_ERROR", "error_detail": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
