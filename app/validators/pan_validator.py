import re


class PANValidator:

    PAN_PATTERN = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")

    # 4th PAN character represents holder type
    VALID_HOLDER_TYPES = {
        "P",  # Individual
        "C",  # Company
        "H",  # HUF
        "F",  # Firm
        "A",  # Association of Persons
        "T",  # Trust
        "B",  # Body of Individuals
        "L",  # Local Authority
        "J",  # Artificial Juridical Person
        "G"   # Government
    }

    def validate(self, parsed_fields):

        pan = (
            parsed_fields
            .get("pan_number", {})
            .get("value")
        )

        name = (
            parsed_fields
            .get("name", {})
            .get("value")
        )

        dob = (
            parsed_fields
            .get("dob", {})
            .get("value")
        )

        format_valid = bool(
            pan and self.PAN_PATTERN.match(pan)
        )

        holder_type_valid = bool(
            format_valid
            and pan[3] in self.VALID_HOLDER_TYPES
        )

        required_fields_present = bool(
            pan and name and dob
        )

        valid = (
            format_valid
            and holder_type_valid
            and required_fields_present
        )

        return {
            "document_valid": valid,
            "checks": {
                "pan_format_valid": format_valid,
                "holder_type_valid": holder_type_valid,
                "required_fields_present": required_fields_present
            }
        }