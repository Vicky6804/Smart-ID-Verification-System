from ultralytics import YOLO


class DocumentDetector:
    def __init__(self, model_path: str, confidence_threshold: float = 0.5):
        self.model = YOLO(model_path)
        self.confidence_threshold = confidence_threshold

    def detect(self, image):
        results = self.model.predict(
            image,
            conf=self.confidence_threshold,
            verbose=False
        )

        boxes = results[0].boxes

        if boxes is None or len(boxes) == 0:
            return {
                "detected": False,
                "crop": None,
                "confidence": 0.0,
                "bbox": None
            }

        # Pick highest-confidence document
        best_index = boxes.conf.argmax()

        confidence = float(boxes.conf[best_index])
        x1, y1, x2, y2 = map(
            int,
            boxes.xyxy[best_index].tolist()
        )

        crop = image[y1:y2, x1:x2]

        return {
            "detected": True,
            "crop": crop,
            "confidence": round(confidence, 4),
            "bbox": [x1, y1, x2, y2]
        }