from datetime import datetime, date


class PassportValidator:

    WEIGHTS = [7, 3, 1]

    def _char_value(self, char):

        if char.isdigit():
            return int(char)

        if "A" <= char <= "Z":
            return ord(char) - ord("A") + 10

        if char == "<":
            return 0

        return 0

    def _check_digit(self, text, expected):

        if not expected.isdigit():
            return False

        total = 0

        for i, char in enumerate(text):

            total += (
                self._char_value(char)
                * self.WEIGHTS[i % 3]
            )

        calculated = total % 10

        return calculated == int(expected)

    def _normalize_mrz(self, text):

        return (
            text.upper()
            .replace(" ", "")
            .replace("«", "<")
            .strip()
        )

    def _parse_expiry(self, raw_date):

        if len(raw_date) != 6:
            return None

        try:

            yy = int(raw_date[:2])
            mm = int(raw_date[2:4])
            dd = int(raw_date[4:6])

            current_year = date.today().year

            year = 2000 + yy

            # Prevent values such as 2095
            # for old expired passports
            if year > current_year + 20:
                year = 1900 + yy

            return date(
                year,
                mm,
                dd
            )

        except ValueError:
            return None

    def validate(self, parsed_fields):

        passport = (
            parsed_fields
            .get("passport_number", {})
            .get("value")
        )

        name = (
            parsed_fields
            .get("name", {})
            .get("value")
        )

        mrz_data = parsed_fields.get(
            "mrz",
            {}
        )

        mrz_lines = mrz_data.get(
            "lines",
            []
        )

        passport_number_check = False
        dob_check = False
        expiry_check = False
        composite_check = False
        not_expired = False

        # Standard TD3 passport MRZ
        if len(mrz_lines) >= 2:

            line2 = self._normalize_mrz(
                mrz_lines[-1]
            )

            if len(line2) >= 44:

                line2 = line2[:44]

                # Passport number
                passport_number_check = (
                    self._check_digit(
                        line2[0:9],
                        line2[9]
                    )
                )

                # DOB YYMMDD
                dob_check = self._check_digit(
                    line2[13:19],
                    line2[19]
                )

                # Expiry YYMMDD
                expiry_check = self._check_digit(
                    line2[21:27],
                    line2[27]
                )

                # Composite checksum
                composite_data = (
                    line2[0:10]
                    + line2[13:20]
                    + line2[21:43]
                )

                composite_check = (
                    self._check_digit(
                        composite_data,
                        line2[43]
                    )
                )

                expiry_date = self._parse_expiry(
                    line2[21:27]
                )

                if expiry_date:
                    not_expired = (
                        expiry_date >= date.today()
                    )

        required_fields_present = bool(
            passport and name
        )

        mrz_valid = (
            passport_number_check
            and dob_check
            and expiry_check
            and composite_check
        )

        valid = (
            required_fields_present
            and mrz_valid
            and not_expired
        )

        return {
            "document_valid": valid,

            "checks": {
                "required_fields_present":
                    required_fields_present,

                "passport_number_checksum":
                    passport_number_check,

                "dob_checksum":
                    dob_check,

                "expiry_checksum":
                    expiry_check,

                "mrz_composite_checksum":
                    composite_check,

                "mrz_valid":
                    mrz_valid,

                "document_not_expired":
                    not_expired
            }
        }