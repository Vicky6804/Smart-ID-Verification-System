from datetime import datetime
import re


class IDValidator:
    # Verhoeff algorithm matrices for UIDAI Aadhaar validation
    _d = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
        [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
        [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
        [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
        [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
        [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
        [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
    ]

    _p = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
        [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
        [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
        [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
    ]

    _inv = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]

    @classmethod
    def validate_verhoeff(cls, number_str: str) -> bool:
        """
        Validates 12-digit Indian Aadhaar numbers using the official Verhoeff Algorithm.
        """
        if not number_str or not number_str.isdigit() or len(number_str) != 12:
            return False

        c = 0
        reversed_digits = [int(x) for x in reversed(number_str)]

        for i, digit in enumerate(reversed_digits):
            c = cls._d[c][cls._p[i % 8][digit]]

        return bool(c == 0)

    @staticmethod
    def parse_pan_category(pan_number: str) -> dict:
        """
        Validates PAN 4th character for entity classification.
        P - Individual / Person
        C - Company
        H - Hindu Undivided Family
        F - Partnership Firm
        T - Trust
        """
        if not pan_number or len(pan_number) != 10:
            return {"valid": False, "category": "INVALID"}

        type_char = pan_number[3].upper()
        categories = {
            'P': "INDIVIDUAL",
            'C': "COMPANY",
            'H': "HUF",
            'F': "FIRM",
            'A': "AOP",
            'T': "TRUST",
            'B': "BOI",
            'L': "LOCAL_AUTHORITY",
            'J': "ARTIFICIAL_JURIDICAL",
            'G': "GOVERNMENT"
        }

        category_name = categories.get(type_char, "UNKNOWN")
        is_individual = (type_char == 'P')

        return {
            "valid": bool(category_name != "UNKNOWN"),
            "category": category_name,
            "is_individual": is_individual
        }

    @staticmethod
    def calculate_age(dob_str: str) -> tuple[int | None, bool]:
        """
        Calculates age from DOB string (DD/MM/YYYY or DD-MM-YYYY)
        and checks if user is adult (age >= 18).
        """
        if not dob_str:
            return None, False

        clean_dob = dob_str.replace("-", "/").replace(".", "/")
        try:
            birth_date = datetime.strptime(clean_dob, "%d/%m/%Y")
            today = datetime.today()
            age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
            is_adult = bool(age >= 18)
            return int(age), is_adult
        except Exception:
            return None, False