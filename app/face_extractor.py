import cv2
import numpy as np

class FaceExtractor:
    def __init__(self):
        # Fallback to direct cascade path if cv2.data is unavailable
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

    def extract_face(self, img: np.ndarray):
        try:
            if self.face_cascade.empty():
                return None, False

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # Detect faces
            faces = self.face_cascade.detectMultiScale(
                gray, 
                scaleFactor=1.1, 
                minNeighbors=4, 
                minSize=(30, 30)
            )

            if len(faces) == 0:
                return None, False

            # Pick largest detected face box
            x, y, w, h = max(faces, key=lambda item: item[2] * item[3])
            face_crop = img[y:y+h, x:x+w]
            return face_crop, True
        except Exception:
            return None, False