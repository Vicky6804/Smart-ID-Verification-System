from fastapi import FastAPI, UploadFile, File, HTTPException
import traceback
from app.quality_check import QualityChecker
from app.ocr_engine import DocumentOCREngine
from app.face_extractor import FaceExtractor

app = FastAPI(title="Smart ID Verification Engine", version="1.0.0")

# Pre-load engines into memory
quality_checker = QualityChecker()
ocr_engine = DocumentOCREngine(languages=['en'])
face_extractor = FaceExtractor()

@app.post("/verify-id")
async def verify_id(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    try:
        image_bytes = await file.read()

        # 1. Quality Check
        qc_result = quality_checker.inspect(image_bytes)
        if not bool(qc_result["passed"]):
            return {
                "status": "REJECTED",
                "reason": "Image failed quality checks (Blur / Glare / Low Light)",
                "quality_metrics": qc_result.get("metrics", {})
            }

        img_cv = qc_result["image_cv"]

        # 2. OCR Extraction & Parsing
        full_text, _ = ocr_engine.extract_text(img_cv)
        parsed_fields = ocr_engine.parse_fields(full_text)

        # 3. Face Detection
        _, face_found = face_extractor.extract_face(img_cv)

        # 4. Decision Logic
        has_id = bool(parsed_fields.get("id_number"))
        doc_type = str(parsed_fields.get("document_type", "UNKNOWN"))
        is_approved = bool(has_id and doc_type != "UNKNOWN")

        return {
            "status": "APPROVED" if is_approved else "MANUAL_REVIEW",
            "document_type": doc_type,
            "extracted_data": {
                "id_number": parsed_fields.get("id_number"),
                "dob": parsed_fields.get("dob"),
                "name": parsed_fields.get("name")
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
        return {
            "status": "SERVER_ERROR",
            "error_detail": str(e)
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)