import re


class PANParser:

    PAN_PATTERN = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")

    DOB_PATTERN = re.compile(
        r"\b(0[1-9]|[12][0-9]|3[01])[-/.]"
        r"(0[1-9]|1[0-2])[-/.]"
        r"(19|20)\d{2}\b"
    )

    IGNORE_LINES = [
        "INCOME TAX",
        "DEPARTMENT",
        "GOVT",
        "GOVERNMENT",
        "INDIA",
        "PERMANENT ACCOUNT",
        "NUMBER CARD",
        "SIGNATURE",
        "DATE OF BIRTH",
        "BIRTH"
    ]

    def _normalize(self, text):
        return " ".join(
            text.upper().strip().split()
        )

    def _clean_label(self, text):
        """
        Converts:
        /Name
        नाम / Name
        NAME:
        -> NAME
        """
        text = text.upper()

        text = re.sub(
            r"[^A-Z ]",
            " ",
            text
        )

        return " ".join(
            text.split()
        )

    def _is_noise(self, text):

        text = self._normalize(text)

        return any(
            word in text
            for word in self.IGNORE_LINES
        )

    def _sort_results(self, raw_results):

        def position(item):

            box = item.get("box", [])

            if not box:
                return (0, 0)

            # Format:
            # [x1, y1, x2, y2]
            if (
                len(box) == 4
                and isinstance(
                    box[0],
                    (int, float)
                )
            ):

                x1, y1, _, _ = box

                return (y1, x1)

            # Format:
            # [[x,y], [x,y], ...]
            try:

                xs = [
                    point[0]
                    for point in box
                ]

                ys = [
                    point[1]
                    for point in box
                ]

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

    def _next_valid_line(
        self,
        lines,
        start_index
    ):

        for i in range(
            start_index + 1,
            min(
                start_index + 5,
                len(lines)
            )
        ):

            text = self._normalize(
                lines[i]["text"]
            )

            cleaned = self._clean_label(
                text
            )

            if not text:
                continue

            if self._is_noise(text):
                continue

            # Skip labels
            if "NAME" in cleaned:
                continue

            if "FATHER" in cleaned:
                continue

            if "BIRTH" in cleaned:
                continue

            # Skip PAN number
            compact = re.sub(
                r"[^A-Z0-9]",
                "",
                text
            )

            if self.PAN_PATTERN.search(
                compact
            ):
                continue

            # Skip DOB
            if self.DOB_PATTERN.search(
                text
            ):
                continue

            return lines[i]

        return None

    def parse(
        self,
        full_text,
        raw_results
    ):

        lines = self._sort_results(
            raw_results
        )

        pan_number = None
        pan_confidence = None

        dob = None
        dob_confidence = None

        name = None
        name_confidence = None

        father_name = None
        father_confidence = None

        # --------------------------------
        # PAN NUMBER
        # --------------------------------

        for item in lines:

            text = self._normalize(
                item["text"]
            )

            compact = re.sub(
                r"[^A-Z0-9]",
                "",
                text
            )

            match = self.PAN_PATTERN.search(
                compact
            )

            if match:

                pan_number = match.group()

                pan_confidence = round(
                    float(
                        item["confidence"]
                    ),
                    4
                )

                break

        # --------------------------------
        # DATE OF BIRTH
        # --------------------------------

        for item in lines:

            text = self._normalize(
                item["text"]
            )

            match = self.DOB_PATTERN.search(
                text
            )

            if match:

                dob = match.group()

                dob_confidence = round(
                    float(
                        item["confidence"]
                    ),
                    4
                )

                break

        # --------------------------------
        # FATHER NAME
        # --------------------------------

        for index, item in enumerate(
            lines
        ):

            cleaned = self._clean_label(
                item["text"]
            )

            if (
                "FATHER" in cleaned
                and "NAME" in cleaned
            ):

                result = self._next_valid_line(
                    lines,
                    index
                )

                if result:

                    father_name = (
                        result["text"]
                        .strip()
                    )

                    father_confidence = round(
                        float(
                            result[
                                "confidence"
                            ]
                        ),
                        4
                    )

                break

        # --------------------------------
        # PERSON NAME
        # --------------------------------

        for index, item in enumerate(
            lines
        ):

            original_text = item["text"]

            cleaned = self._clean_label(
                original_text
            )

            # Match:
            # Name
            # /Name
            # नाम / Name
            # NAME:
            if (
                "NAME" in cleaned
                and "FATHER" not in cleaned
            ):

                # Case:
                # "Name Vignesh Kumar"
                remaining = re.sub(
                    r".*?\bNAME\b[:\s/-]*",
                    "",
                    original_text,
                    flags=re.IGNORECASE
                ).strip()

                # If actual name exists
                # on same OCR line
                if (
                    remaining
                    and len(remaining) > 2
                ):

                    name = remaining

                    name_confidence = round(
                        float(
                            item[
                                "confidence"
                            ]
                        ),
                        4
                    )

                else:

                    # Otherwise find text below
                    result = (
                        self._next_valid_line(
                            lines,
                            index
                        )
                    )

                    if result:

                        name = (
                            result["text"]
                            .strip()
                        )

                        name_confidence = round(
                            float(
                                result[
                                    "confidence"
                                ]
                            ),
                            4
                        )

                break

        return {

            "document_type": "PAN",

            "pan_number": {
                "value": pan_number,
                "confidence":
                    pan_confidence,
                "valid":
                    pan_number is not None
            },

            "name": {
                "value": name,
                "confidence":
                    name_confidence
            },

            "father_name": {
                "value": father_name,
                "confidence":
                    father_confidence
            },

            "dob": {
                "value": dob,
                "confidence":
                    dob_confidence
            }
        }