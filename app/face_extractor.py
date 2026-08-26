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
        """Detects and crops the primary face from an ID card or a selfie photo."""
        if img is None or self.face_cascade is None or self.face_cascade.empty():
            return None, False

        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # Equalize histogram to boost facial edge contrast
            gray_eq = cv2.equalizeHist(gray)

            faces = self.face_cascade.detectMultiScale(
                gray_eq,
                scaleFactor=1.1,
                minNeighbors=4,
                minSize=(20, 20)
            )

            if len(faces) == 0:
                # Fallback without histogram equalization
                faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3, minSize=(20, 20))

            if len(faces) == 0:
                return None, False

            # Select largest detected face box
            x, y, w, h = max(faces, key=lambda item: item[2] * item[3])
            
            # Add small 10% margin around the face for better feature extraction
            pad_h = int(h * 0.1)
            pad_w = int(w * 0.1)
            y1 = max(0, y - pad_h)
            y2 = min(img.shape[0], y + h + pad_h)
            x1 = max(0, x - pad_w)
            x2 = min(img.shape[1], x + w + pad_w)

            face_crop = img[y1:y2, x1:x2]
            return face_crop, True

        except Exception as e:
            print(f"Face Extraction Error: {e}")
            return None, False