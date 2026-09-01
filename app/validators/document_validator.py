from app.validators.pan_validator import PANValidator
from app.validators.aadhaar_validator import AadhaarValidator
from app.validators.passport_validator import PassportValidator


class DocumentValidator:

    def __init__(self):

        self.validators = {
            "PAN": PANValidator(),
            "AADHAAR": AadhaarValidator(),
            "PASSPORT": PassportValidator()
        }

    def validate(
        self,
        document_type,
        parsed_fields
    ):

        validator = self.validators.get(
            document_type
        )

        if validator is None:

            return {
                "document_valid": False,
                "checks": {},
                "reason":
                    "Unsupported document type"
            }

        return validator.validate(
            parsed_fields
        )