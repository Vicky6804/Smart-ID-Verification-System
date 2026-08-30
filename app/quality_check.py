import cv2
import numpy as np


class QualityChecker:
    def __init__(self, blur_threshold: float = 50.0, glare_threshold: float = 0.65, dark_threshold: float = 30.0):
        self.blur_threshold = blur_threshold
        self.glare_threshold = glare_threshold
        self.dark_threshold = dark_threshold

    def inspect(self, image_bytes: bytes, is_selfie: bool = False) -> dict:
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            return {
                "passed": False,
                "error": "Failed to decode image bytes",
                "metrics": {
                    "blur_score": 0.0,
                    "is_blurred": True,
                    "glare_ratio": 0.0,
                    "has_glare": False,
                    "brightness": 0.0,
                    "is_too_dark": True
                },
                "image_cv": None
            }

        # Convert to Grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # 1. Blur calculation
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        # Selfies have smoother features than printed text, use lower threshold (20 vs 50)
        current_blur_thresh = 20.0 if is_selfie else self.blur_threshold
        is_blurred = bool(blur_score < current_blur_thresh)

        # 2. Glare calculation (Ignore top 2% saturated highlights)
        glare_pixels = int(np.sum(gray >= 252))
        glare_ratio = float(glare_pixels / gray.size)
        # Screenshots/selfies might have white padding
        current_glare_thresh = 0.45 if is_selfie else self.glare_threshold
        has_glare = bool(glare_ratio > current_glare_thresh)

        # 3. Brightness calculation
        brightness = float(np.mean(gray))
        is_too_dark = bool(brightness < self.dark_threshold)

        passed = bool((not is_blurred) and (not has_glare) and (not is_too_dark))

        return {
            "passed": passed,
            "metrics": {
                "blur_score": round(blur_score, 2),
                "is_blurred": is_blurred,
                "glare_ratio": round(glare_ratio, 4),
                "has_glare": has_glare,
                "brightness": round(brightness, 2),
                "is_too_dark": is_too_dark
            },
            "image_cv": img
        }