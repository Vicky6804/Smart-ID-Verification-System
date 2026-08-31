import re


class AadhaarParser:

    AADHAAR_PATTERN = re.compile(
        r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"
    )

    DOB_PATTERN = re.compile(
        r"\b(0[1-9]|[12][0-9]|3[01])[-/.]"
        r"(0[1-9]|1[0-2])[-/.]"
        r"(19|20)\d{2}\b"
    )

    YOB_PATTERN = re.compile(
        r"\b(?:YOB|YEAR OF BIRTH)[:\s]*(19|20)\d{2}\b",
        re.IGNORECASE
    )

    IGNORE_LINES = [
        "GOVERNMENT OF INDIA",
        "GOVT OF INDIA",
        "GOVT. OF INDIA",
        "UNIQUE IDENTIFICATION",
        "AUTHORITY OF INDIA",
        "AADHAAR",
        "AADHAR",
        "VID",
        "ENROLMENT",
        "HELP",
        "WWW",
        "1947"
    ]

    def _normalize(self, text):
        return " ".join(
            text.upper().strip().split()
        )

    def _sort_results(self, raw_results):

        def position(item):

            box = item.get("box", [])

            if not box:
                return (0, 0)

            # [x1, y1, x2, y2]
            if (
                len(box) == 4
                and isinstance(box[0], (int, float))
            ):
                x1, y1, _, _ = box
                return (y1, x1)

            # [[x,y], [x,y] ...]
            try:
                xs = [p[0] for p in box]
                ys = [p[1] for p in box]

                return (
                    min(ys),
                    min(xs)
                )

            except Exception:
                return (0, 0)

        return sorted(
            raw_results,
            key=position
        )

    def _is_noise(self, text):

        text = self._normalize(text)

        return any(
            phrase in text
            for phrase in self.IGNORE_LINES
        )

    def _is_possible_name(self, text):

        text = self._normalize(text)

        if not text:
            return False

        if self._is_noise(text):
            return False

        if self.AADHAAR_PATTERN.search(text):
            return False

        if self.DOB_PATTERN.search(text):
            return False

        if "DOB" in text:
            return False

        if "YEAR OF BIRTH" in text:
            return False

        if "YOB" in text:
            return False

        if text in [
            "MALE",
            "FEMALE",
            "TRANSGENDER"
        ]:
            return False

        # Names should mainly contain letters/spaces
        letters = re.sub(
            r"[^A-Z ]",
            "",
            text
        ).strip()

        return (
            len(letters) >= 3
            and len(letters.split()) <= 6
        )

    def parse(
        self,
        full_text,
        raw_results
    ):

        lines = self._sort_results(
            raw_results
        )

        aadhaar_number = None
        aadhaar_confidence = None

        dob = None
        dob_confidence = None

        yob = None
        yob_confidence = None

        gender = None
        gender_confidence = None

        name = None
        name_confidence = None

        dob_index = None
        gender_index = None

        # --------------------------------
        # AADHAAR NUMBER
        # --------------------------------

        for item in lines:

            text = self._normalize(
                item["text"]
            )

            match = self.AADHAAR_PATTERN.search(
                text
            )

            if match:

                # Remove spaces / hyphens
                aadhaar_number = re.sub(
                    r"\D",
                    "",
                    match.group()
                )

                aadhaar_confidence = round(
                    float(item["confidence"]),
                    4
                )

                break

        # --------------------------------
        # DOB
        # --------------------------------

        for index, item in enumerate(lines):

            text = self._normalize(
                item["text"]
            )

            match = self.DOB_PATTERN.search(
                text
            )

            if match:

                dob = match.group()
                dob_index = index

                dob_confidence = round(
                    float(item["confidence"]),
                    4
                )

                break

        # --------------------------------
        # YEAR OF BIRTH
        # --------------------------------

        if dob is None:

            for index, item in enumerate(lines):

                text = self._normalize(
                    item["text"]
                )

                match = self.YOB_PATTERN.search(
                    text
                )

                if match:

                    year_match = re.search(
                        r"(19|20)\d{2}",
                        text
                    )

                    if year_match:
                        yob = year_match.group()

                    dob_index = index

                    yob_confidence = round(
                        float(item["confidence"]),
                        4
                    )

                    break

        # --------------------------------
        # GENDER
        # --------------------------------

        for index, item in enumerate(lines):

            text = self._normalize(
                item["text"]
            )

            if "FEMALE" in text:

                gender = "FEMALE"
                gender_index = index

            elif "MALE" in text:

                gender = "MALE"
                gender_index = index

            elif "TRANSGENDER" in text:

                gender = "TRANSGENDER"
                gender_index = index

            else:
                continue

            gender_confidence = round(
                float(item["confidence"]),
                4
            )

            break

        # --------------------------------
        # NAME
        # --------------------------------

        # Aadhaar often doesn't contain
        # a literal "Name:" label.
        #
        # Usually:
        #
        # Name
        # DOB
        # Gender
        #
        # So search backwards from DOB.

        anchor_index = (
            dob_index
            if dob_index is not None
            else gender_index
        )

        if anchor_index is not None:

            for i in range(
                anchor_index - 1,
                max(-1, anchor_index - 5),
                -1
            ):

                candidate = lines[i]

                text = candidate["text"]

                if self._is_possible_name(
                    text
                ):

                    name = text.strip()

                    name_confidence = round(
                        float(
                            candidate["confidence"]
                        ),
                        4
                    )

                    break

        return {

            "document_type": "AADHAAR",

            "aadhaar_number": {
                "value": aadhaar_number,
                "confidence": aadhaar_confidence,
                "valid":
                    aadhaar_number is not None
                    and len(aadhaar_number) == 12
            },

            "name": {
                "value": name,
                "confidence": name_confidence
            },

            "dob": {
                "value": dob,
                "confidence": dob_confidence
            },

            "year_of_birth": {
                "value": yob,
                "confidence": yob_confidence
            },

            "gender": {
                "value": gender,
                "confidence": gender_confidence
            }
        }