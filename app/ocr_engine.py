from paddleocr import PaddleOCR


class DocumentOCREngine:

    def __init__(self):

        self.ocr = PaddleOCR(
            lang="en",

            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,

            device="cpu",
            enable_mkldnn=False
        )

    def extract_text(self, image):

        results = self.ocr.predict(image)

        extracted = []

        for result in results:

            data = result.json

            texts = data["res"]["rec_texts"]
            scores = data["res"]["rec_scores"]
            boxes = data["res"]["rec_boxes"]

            for text, score, box in zip(
                texts,
                scores,
                boxes
            ):

                extracted.append({
                    "text": text,
                    "confidence": float(score),
                    "box": box.tolist()
                    if hasattr(box, "tolist")
                    else box
                })

        full_text = "\n".join(
            item["text"]
            for item in extracted
        )

        return full_text, extracted