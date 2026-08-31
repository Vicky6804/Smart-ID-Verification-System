from app.parsers.pan_parser import PANParser
from app.parsers.aadhaar_parser import AadhaarParser
from app.parsers.passport_parser import PassportParser


class DocumentParser:

    def __init__(self):
        self.parsers = {
            "PAN": PANParser(),
            "AADHAAR": AadhaarParser(),
            "PASSPORT": PassportParser()
        }

    def parse(self, document_type, full_text, raw_results):

        parser = self.parsers.get(document_type)

        if parser is None:
            return {
                "document_type": document_type,
                "error": "Unsupported document type"
            }

        return parser.parse(
            full_text,
            raw_results
        )