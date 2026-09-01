class VerificationEngine:

    def verify_document(
        self,
        quality_passed: bool,
        classification: dict,
        validation: dict,
        id_number_found: bool
    ):

        reasons = []
        risk_score = 0.0

        # Quality
        if not quality_passed:
            return {
                "status": "REJECTED",
                "risk_score": 1.0,
                "reasons": ["Image quality failed"]
            }

        # Classification confidence
        if not classification.get("is_confident", False):
            reasons.append(
                "Low document classification confidence"
            )
            risk_score += 0.30

        # Document validation
        if not validation.get("document_valid", False):
            reasons.append(
                "Document validation failed"
            )
            risk_score += 0.45

        # ID number
        if not id_number_found:
            reasons.append(
                "ID number not detected"
            )
            risk_score += 0.35

        risk_score = min(
            risk_score,
            1.0
        )

        if risk_score >= 0.70:
            status = "REJECTED"

        elif risk_score >= 0.25:
            status = "MANUAL_REVIEW"

        else:
            status = "APPROVED"

        return {
            "status": status,
            "risk_score": round(
                risk_score,
                2
            ),
            "reasons": reasons
        }


    def verify_identity(
        self,
        quality_passed: bool,
        classification: dict,
        validation: dict,
        id_number_found: bool,
        face_result: dict
    ):

        # First verify document
        document_result = self.verify_document(
            quality_passed,
            classification,
            validation,
            id_number_found
        )

        reasons = document_result[
            "reasons"
        ].copy()

        risk_score = float(
            document_result[
                "risk_score"
            ]
        )

        # --------------------------------
        # Face mismatch = immediate reject
        # --------------------------------

        if not face_result.get(
            "is_match",
            False
        ):

            return {
                "status": "REJECTED",
                "risk_score": 1.0,
                "reasons": reasons + [
                    "Face verification failed"
                ]
            }

        # --------------------------------
        # Convert biometric confidence
        # --------------------------------

        confidence = face_result.get(
            "confidence",
            0.0
        )

        if isinstance(
            confidence,
            str
        ):

            confidence = (
                confidence
                .replace("%", "")
                .strip()
            )

            try:
                confidence = float(
                    confidence
                )

            except ValueError:
                confidence = 0.0

        else:

            try:
                confidence = float(
                    confidence
                )

            except (
                TypeError,
                ValueError
            ):
                confidence = 0.0


        # Convert:
        # 85 -> 0.85
        # 85.5 -> 0.855
        if confidence > 1:
            confidence /= 100


        # --------------------------------
        # Weak biometric confidence
        # --------------------------------

        if confidence < 0.60:

            reasons.append(
                "Low biometric confidence"
            )

            risk_score += 0.30


        risk_score = min(
            float(risk_score),
            1.0
        )


        # --------------------------------
        # Final decision
        # --------------------------------

        if risk_score >= 0.70:
            status = "REJECTED"

        elif risk_score >= 0.25:
            status = "MANUAL_REVIEW"

        else:
            status = "VERIFIED"


        return {
            "status": status,

            "risk_score": round(
                risk_score,
                2
            ),

            "reasons": reasons
        }