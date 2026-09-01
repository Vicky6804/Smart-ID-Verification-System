import traceback

from fastapi import FastAPI, File, HTTPException, UploadFile

from app.document_classifier import DocumentClassifier
from app.document_parser import DocumentParser
from app.face_matcher import FaceMatcher
from app.ocr_engine import DocumentOCREngine
from app.quality_check import QualityChecker
from app.validators.document_validator import DocumentValidator
from app.verification_engine import VerificationEngine


app = FastAPI(
    title="Smart ID Verification Engine",
    version="3.1.0",
)


# ==================================================
# LOAD MODELS ONCE
# ==================================================

quality_checker = QualityChecker()

ocr_engine = DocumentOCREngine()

face_matcher = FaceMatcher()

document_classifier = DocumentClassifier(
    "models/best_document_classifier.pth"
)

document_parser = DocumentParser()

document_validator = DocumentValidator()

verification_engine = VerificationEngine()


# ==================================================
# HELPER
# ==================================================

def get_id_number(
    parsed_fields: dict,
    doc_type: str
) -> str | None:

    if doc_type == "PAN":
        field = parsed_fields.get(
            "pan_number",
            {}
        )

    elif doc_type == "AADHAAR":
        field = parsed_fields.get(
            "aadhaar_number",
            {}
        )

    elif doc_type == "PASSPORT":
        field = parsed_fields.get(
            "passport_number",
            {}
        )

    else:
        return None

    return field.get("value")


# ==================================================
# DOCUMENT ONLY
# ==================================================

@app.post("/verify-id")
async def verify_id(
    file: UploadFile = File(...)
):

    if (
        not file.content_type
        or not file.content_type.startswith("image/")
    ):
        raise HTTPException(
            status_code=400,
            detail="File must be an image."
        )

    try:

        # --------------------------------
        # 1. Read image
        # --------------------------------

        image_bytes = await file.read()


        # --------------------------------
        # 2. Quality check
        # --------------------------------

        qc_result = quality_checker.inspect(
            image_bytes,
            is_selfie=False
        )

        if not qc_result["passed"]:

            return {
                "status": "REJECTED",
                "reason": "Image failed quality checks.",
                "quality_metrics":
                    qc_result.get("metrics", {})
            }


        document_img = qc_result["image_cv"]


        # --------------------------------
        # 3. Document classification
        # --------------------------------

        classification = (
            document_classifier.classify(
                document_img
            )
        )

        doc_type = classification[
            "document_type"
        ]


        # --------------------------------
        # 4. OCR
        # --------------------------------

        full_text, raw_results = (
            ocr_engine.extract_text(
                document_img
            )
        )


        # --------------------------------
        # 5. Parse document fields
        # --------------------------------

        parsed_fields = (
            document_parser.parse(
                doc_type,
                full_text,
                raw_results
            )
        )


        # --------------------------------
        # 6. Validate document
        # --------------------------------

        validation = (
            document_validator.validate(
                doc_type,
                parsed_fields
            )
        )


        id_number = get_id_number(
            parsed_fields,
            doc_type
        )


        # --------------------------------
        # 7. Face presence
        # --------------------------------

        face_tensor, _ = (
            face_matcher.extract_aligned_face(
                document_img
            )
        )


        # --------------------------------
        # 8. Verification decision
        # --------------------------------

        decision = (
            verification_engine.verify_document(
                quality_passed=True,
                classification=classification,
                validation=validation,
                id_number_found=(
                    id_number is not None
                )
            )
        )


        # --------------------------------
        # 9. Response
        # --------------------------------

        return {

            "status":
                decision["status"],

            "verification_decision":
                decision,

            "document_classification": {

                "type":
                    doc_type,

                "confidence":
                    classification["confidence"],

                "probabilities":
                    classification["probabilities"]
            },

            "document_validation":
                validation,

            "extracted_data":
                parsed_fields,

            "checks": {

                "quality_passed":
                    True,

                "document_classified":
                    classification[
                        "is_confident"
                    ],

                "document_valid":
                    validation[
                        "document_valid"
                    ],

                "id_number_found":
                    id_number is not None,

                "face_detected":
                    face_tensor is not None
            },

            "quality_metrics":
                qc_result["metrics"],

            "raw_text_detected":
                full_text
        }


    except Exception as e:

        print(
            "VERIFY-ID ERROR:\n",
            traceback.format_exc()
        )

        return {
            "status": "SERVER_ERROR",
            "error_detail": str(e)
        }


# ==================================================
# DOCUMENT + SELFIE
# ==================================================

@app.post("/verify-and-match")
async def verify_and_match(

    id_card: UploadFile = File(...),

    selfie: UploadFile = File(...)

):

    try:

        # --------------------------------
        # 1. Read files
        # --------------------------------

        id_bytes = await id_card.read()

        selfie_bytes = await selfie.read()


        # --------------------------------
        # 2. Quality checks
        # --------------------------------

        qc_id = quality_checker.inspect(
            id_bytes,
            is_selfie=False
        )

        qc_selfie = quality_checker.inspect(
            selfie_bytes,
            is_selfie=True
        )


        if not qc_id["passed"]:

            return {
                "status": "REJECTED",

                "reason":
                    "ID Card failed quality check.",

                "id_card_quality":
                    qc_id.get(
                        "metrics",
                        {}
                    )
            }


        if not qc_selfie["passed"]:

            return {
                "status": "REJECTED",

                "reason":
                    "Selfie failed quality check.",

                "selfie_quality":
                    qc_selfie.get(
                        "metrics",
                        {}
                    )
            }


        document_img = qc_id[
            "image_cv"
        ]

        selfie_img = qc_selfie[
            "image_cv"
        ]


        # --------------------------------
        # 3. Document classification
        # --------------------------------

        classification = (
            document_classifier.classify(
                document_img
            )
        )

        doc_type = classification[
            "document_type"
        ]


        # --------------------------------
        # 4. OCR
        # --------------------------------

        full_text, raw_results = (
            ocr_engine.extract_text(
                document_img
            )
        )


        # --------------------------------
        # 5. Parsing
        # --------------------------------

        parsed_fields = (
            document_parser.parse(
                doc_type,
                full_text,
                raw_results
            )
        )


        # --------------------------------
        # 6. Document validation
        # --------------------------------

        validation = (
            document_validator.validate(
                doc_type,
                parsed_fields
            )
        )


        id_number = get_id_number(
            parsed_fields,
            doc_type
        )


        # ================================================
        # 7. FACE MATCH
        # match_result IS CREATED HERE FIRST
        # ================================================

        match_result = (
            face_matcher.compare_faces(
                document_img,
                selfie_img
            )
        )


        # ================================================
        # 8. FINAL DECISION
        # ONLY NOW WE USE match_result
        # ================================================

        decision = (
            verification_engine.verify_identity(

                quality_passed=True,

                classification=
                    classification,

                validation=
                    validation,

                id_number_found=(
                    id_number is not None
                ),

                face_result=
                    match_result
            )
        )


        # --------------------------------
        # 9. Response
        # --------------------------------

        return {

            "status":
                decision["status"],

            "verification_decision":
                decision,

            "document_classification": {

                "type":
                    doc_type,

                "confidence":
                    classification["confidence"],

                "probabilities":
                    classification["probabilities"]
            },

            "document_validation":
                validation,

            "extracted_data":
                parsed_fields,

            "checks": {

                "quality_passed":
                    True,

                "document_classified":
                    classification[
                        "is_confident"
                    ],

                "document_valid":
                    validation[
                        "document_valid"
                    ],

                "id_number_found":
                    id_number is not None,

                "face_match":
                    match_result[
                        "is_match"
                    ]
            },

            "biometric_verification": {

                "face_match_score":
                    match_result[
                        "match_score"
                    ],

                "cosine_similarity":
                    match_result[
                        "cosine_similarity"
                    ],

                "is_same_person":
                    match_result[
                        "is_match"
                    ],

                "confidence":
                    match_result[
                        "confidence"
                    ]
            },

            "quality_metrics": {

                "id_card":
                    qc_id["metrics"],

                "selfie":
                    qc_selfie["metrics"]
            }
        }


    except Exception as e:

        print(
            "VERIFY-AND-MATCH ERROR:\n",
            traceback.format_exc()
        )

        return {
            "status": "SERVER_ERROR",
            "error_detail": str(e)
        }


# ==================================================
# RUN SERVER
# ==================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )