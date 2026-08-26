import cv2
import numpy as np


class FaceExtractor:
    def __init__(self):
        try:
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
        except Exception:
            self.face_cascade = None

    def extract_face(self, img: np.ndarray) -> tuple[np.ndarray | None, bool]:
        if img is None or self.face_cascade is None or self.face_cascade.empty():
            return None, False

        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # Detect faces across scale ranges
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
            )

            if len(faces) == 0:
                # Fallback for dark or low-contrast photos
                gray_eq = cv2.equalizeHist(gray)
                faces = self.face_cascade.detectMultiScale(gray_eq, scaleFactor=1.05, minNeighbors=3, minSize=(25, 25))

            if len(faces) == 0:
                return None, False

            # Take the largest face found
            x, y, w, h = max(faces, key=lambda item: item[2] * item[3])

            # Crop with a slight 5% padding around forehead and chin
            pad = int(min(w, h) * 0.05)
            y1 = max(0, y - pad)
            y2 = min(img.shape[0], y + h + pad)
            x1 = max(0, x - pad)
            x2 = min(img.shape[1], x + w + pad)

            face_crop = img[y1:y2, x1:x2]
            return face_crop, True

        except Exception as e:
            print(f"Face Extractor Error: {e}")
            return None, False