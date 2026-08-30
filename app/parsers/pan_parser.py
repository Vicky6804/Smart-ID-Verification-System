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
        "SIGNATURE"
    ]

    def _normalize(self, text):
        return " ".join(text.upper().strip().split())

    def _is_noise(self, text):
        text = self._normalize(text)

        return any(
            word in text
            for word in self.IGNORE_LINES
        )

    def _sort_results(self, raw_results):
        """
        Sort OCR results from top-to-bottom,
        then left-to-right.
        """

        def position(item):

            box = item.get("box", [])

            if not box:
                return (0, 0)

            # PaddleOCR may return [x1,y1,x2,y2]
            if len(box) == 4 and isinstance(box[0], (int, float)):
                x1, y1, _, _ = box
                return (y1, x1)

            # Or [[x,y], [x,y], ...]
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]

            return (
                min(ys),
                min(xs)
            )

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
            min(start_index + 4, len(lines))
        ):

            text = self._normalize(
                lines[i]["text"]
            )

            if not text:
                continue

            if self._is_noise(text):
                continue

            if "NAME" in text:
                continue

            if "BIRTH" in text:
                continue

            if self.PAN_PATTERN.search(
                text.replace(" ", "")
            ):
                continue

            return lines[i]

        return None

    def parse(self, full_text, raw_results):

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

            # OCR sometimes inserts spaces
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
                    item["confidence"],
                    4
                )

                break

        # --------------------------------
        # DOB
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
                    item["confidence"],
                    4
                )

                break

        # --------------------------------
        # FATHER NAME
        # --------------------------------

        for index, item in enumerate(lines):

            text = self._normalize(
                item["text"]
            )

            if (
                "FATHER" in text
                and "NAME" in text
            ):

                result = self._next_valid_line(
                    lines,
                    index
                )

                if result:

                    father_name = result[
                        "text"
                    ].strip()

                    father_confidence = round(
                        result["confidence"],
                        4
                    )

                break

        # --------------------------------
        # PERSON NAME
        # --------------------------------

        for index, item in enumerate(lines):

            text = self._normalize(
                item["text"]
            )

            if (
                text == "NAME"
                or text.startswith("NAME ")
            ):

                # Don't confuse Father's Name
                if "FATHER" in text:
                    continue

                # Example:
                # NAME VIGNESH M

                remaining = re.sub(
                    r"^NAME[:\s]*",
                    "",
                    item["text"],
                    flags=re.IGNORECASE
                ).strip()

                if remaining:

                    name = remaining

                    name_confidence = round(
                        item["confidence"],
                        4
                    )

                else:

                    result = self._next_valid_line(
                        lines,
                        index
                    )

                    if result:

                        name = result[
                            "text"
                        ].strip()

                        name_confidence = round(
                            result["confidence"],
                            4
                        )

                break

        return {

            "document_type": "PAN",

            "pan_number": {
                "value": pan_number,
                "confidence": pan_confidence,
                "valid": pan_number is not None
            },

            "name": {
                "value": name,
                "confidence": name_confidence
            },

            "father_name": {
                "value": father_name,
                "confidence": father_confidence
            },

            "dob": {
                "value": dob,
                "confidence": dob_confidence
            }
        }