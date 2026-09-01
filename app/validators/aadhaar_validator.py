class AadhaarValidator:

    # Verhoeff multiplication table
    D = [
        [0,1,2,3,4,5,6,7,8,9],
        [1,2,3,4,0,6,7,8,9,5],
        [2,3,4,0,1,7,8,9,5,6],
        [3,4,0,1,2,8,9,5,6,7],
        [4,0,1,2,3,9,5,6,7,8],
        [5,9,8,7,6,0,4,3,2,1],
        [6,5,9,8,7,1,0,4,3,2],
        [7,6,5,9,8,2,1,0,4,3],
        [8,7,6,5,9,3,2,1,0,4],
        [9,8,7,6,5,4,3,2,1,0]
    ]

    # Permutation table
    P = [
        [0,1,2,3,4,5,6,7,8,9],
        [1,5,7,6,2,8,3,0,9,4],
        [5,8,0,3,7,9,6,1,4,2],
        [8,9,1,6,0,4,3,5,2,7],
        [9,4,5,3,1,2,6,8,7,0],
        [4,2,8,6,5,7,3,9,0,1],
        [2,7,9,3,8,0,6,4,1,5],
        [7,0,4,6,9,1,3,2,5,8]
    ]

    def verify_verhoeff(self, number):

        if not number or not number.isdigit():
            return False

        c = 0

        for i, digit in enumerate(
            reversed(number)
        ):
            c = self.D[c][
                self.P[i % 8][int(digit)]
            ]

        return c == 0

    def validate(self, parsed_fields):

        aadhaar = (
            parsed_fields
            .get("aadhaar_number", {})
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

        yob = (
            parsed_fields
            .get("year_of_birth", {})
            .get("value")
        )

        format_valid = bool(
            aadhaar
            and aadhaar.isdigit()
            and len(aadhaar) == 12
        )

        checksum_valid = (
            self.verify_verhoeff(aadhaar)
            if format_valid
            else False
        )

        required_fields_present = bool(
            aadhaar
            and name
            and (dob or yob)
        )

        valid = (
            format_valid
            and checksum_valid
            and required_fields_present
        )

        return {
            "document_valid": valid,
            "checks": {
                "aadhaar_format_valid": format_valid,
                "verhoeff_checksum_valid": checksum_valid,
                "required_fields_present": required_fields_present
            }
        }