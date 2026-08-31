import re
from datetime import datetime


class PassportParser:

    PASSPORT_PATTERN = re.compile(r"\b[A-Z][0-9]{7}\b")
    DATE_PATTERN = re.compile(r"\b\d{2}[A-Z]{3}\d{2}\b")

    def _normalize(self, text):
        return (
            text.upper()
            .replace(" ", "")
            .replace("«", "<")
            .strip()
        )

    def _find_mrz_lines(self, raw_results):
        """
        Finds likely MRZ lines.
        Passport MRZ usually contains many '<' characters
        and is around 44 characters long.
        """

        candidates = []

        for item in raw_results:

            text = self._normalize(
                item["text"]
            )

            if "<" in text and len(text) >= 30:

                candidates.append({
                    "text": text,
                    "confidence": float(
                        item["confidence"]
                    )
                })

        return candidates

    def _parse_mrz_date(self, value):
        """
        MRZ date format:
        YYMMDD
        """

        if not value or len(value) != 6:
            return None

        try:

            yy = int(value[:2])
            mm = int(value[2:4])
            dd = int(value[4:6])

            current_year = datetime.now().year % 100

            # DOB logic:
            # 95 -> 1995
            # 05 -> 2005
            century = (
                1900
                if yy > current_year
                else 2000
            )

            return f"{dd:02d}/{mm:02d}/{century + yy}"

        except Exception:
            return None

    def parse(self, full_text, raw_results):

        passport_number = None
        passport_confidence = None

        surname = None
        given_names = None

        nationality = None

        dob = None
        expiry_date = None

        gender = None

        mrz_valid = False

        # --------------------------------
        # Find MRZ
        # --------------------------------

        mrz_lines = self._find_mrz_lines(
            raw_results
        )

        # --------------------------------
        # Standard passport MRZ = 2 lines
        # --------------------------------

        if len(mrz_lines) >= 2:

            line1 = mrz_lines[-2]["text"]
            line2 = mrz_lines[-1]["text"]

            # --------------------------------
            # LINE 1
            #
            # P<IND
            # SURNAME<<GIVEN<NAMES
            # --------------------------------

            if line1.startswith("P<"):

                names_part = line1[5:]

                name_sections = (
                    names_part.split("<<")
                )

                surname = (
                    name_sections[0]
                    .replace("<", " ")
                    .strip()
                )

                if len(name_sections) > 1:

                    given_names = (
                        name_sections[1]
                        .replace("<", " ")
                        .strip()
                    )

            # --------------------------------
            # LINE 2
            #
            # passport number
            # nationality
            # DOB
            # gender
            # expiry
            # --------------------------------

            if len(line2) >= 28:

                raw_passport = (
                    line2[0:9]
                    .replace("<", "")
                )

                if raw_passport:

                    passport_number = (
                        raw_passport
                    )

                    passport_confidence = round(
                        mrz_lines[-1][
                            "confidence"
                        ],
                        4
                    )

                nationality = (
                    line2[10:13]
                    .replace("<", "")
                )

                dob_raw = line2[13:19]

                dob = self._parse_mrz_date(
                    dob_raw
                )

                gender_raw = line2[20:21]

                if gender_raw == "M":
                    gender = "MALE"

                elif gender_raw == "F":
                    gender = "FEMALE"

                expiry_raw = line2[21:27]

                expiry_date = (
                    self._parse_mrz_date(
                        expiry_raw
                    )
                )

                mrz_valid = True

        # --------------------------------
        # Fallback passport number
        # --------------------------------

        if passport_number is None:

            for item in raw_results:

                text = self._normalize(
                    item["text"]
                )

                match = (
                    self.PASSPORT_PATTERN
                    .search(text)
                )

                if match:

                    passport_number = (
                        match.group()
                    )

                    passport_confidence = round(
                        float(
                            item[
                                "confidence"
                            ]
                        ),
                        4
                    )

                    break

        # --------------------------------
        # Final name
        # --------------------------------

        full_name = None

        if surname and given_names:

            full_name = (
                f"{given_names} {surname}"
            )

        elif surname:

            full_name = surname

        return {

            "document_type": "PASSPORT",

            "passport_number": {
                "value":
                    passport_number,

                "confidence":
                    passport_confidence,

                "valid":
                    passport_number
                    is not None
            },

            "name": {
                "value":
                    full_name
            },

            "surname": {
                "value":
                    surname
            },

            "given_names": {
                "value":
                    given_names
            },

            "nationality": {
                "value":
                    nationality
            },

            "dob": {
                "value":
                    dob
            },

            "gender": {
                "value":
                    gender
            },

            "expiry_date": {
                "value":
                    expiry_date
            },

            "mrz": {
                "detected":
                    len(mrz_lines) >= 2,

                "valid":
                    mrz_valid,

                "lines": [
                    item["text"]
                    for item in mrz_lines
                ]
            }
        }