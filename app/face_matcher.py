import cv2
import numpy as np
import torch
import torch.nn.functional as F
from facenet_pytorch import MTCNN, InceptionResnetV1
from PIL import Image


class FaceMatcher:
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Loading MTCNN & InceptionResnetV1 on {self.device}...")

        # 1. Deep Learning MTCNN Face Detector with 5-point alignment
        self.mtcnn = MTCNN(
            image_size=160, 
            margin=20, 
            min_face_size=30,
            select_largest=True, 
            post_process=True, 
            device=self.device
        )

        # 2. Pretrained Inception-ResNet on VGGFace2
        self.resnet = InceptionResnetV1(pretrained='vggface2').eval().to(self.device)

    def extract_aligned_face(self, img_cv: np.ndarray):
        """Uses Deep MTCNN to detect, align, and crop the face as a normalized PyTorch tensor."""
        if img_cv is None:
            return None, None

        rgb = cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb)

        # Returns 3x160x160 aligned face tensor
        face_tensor = self.mtcnn(pil_img)
        
        # Also extract bounding box for visual preview
        boxes, _ = self.mtcnn.detect(pil_img)
        crop_cv = None
        if boxes is not None and len(boxes) > 0:
            box = boxes[0].astype(int)
            x1, y1, x2, y2 = max(0, box[0]), max(0, box[1]), min(img_cv.shape[1], box[2]), min(img_cv.shape[0], box[3])
            crop_cv = img_cv[y1:y2, x1:x2]

        return face_tensor, crop_cv

    def compare_faces(self, id_img: np.ndarray, selfie_img: np.ndarray, threshold: float = 0.65) -> dict:
        """
        Deep end-to-end face verification:
        1. Detects & aligns faces using MTCNN
        2. Computes 512-D identity embeddings via Inception-Resnet
        3. Returns Cosine Similarity
        """
        face_tensor_id, card_crop = self.extract_aligned_face(id_img)
        face_tensor_selfie, selfie_crop = self.extract_aligned_face(selfie_img)

        if face_tensor_id is None:
            return {
                "status": "REJECTED",
                "reason": "No real face portrait detected on ID card.",
                "is_match": False,
                "match_score": 0.0,
                "cosine_similarity": 0.0
            }

        if face_tensor_selfie is None:
            return {
                "status": "REJECTED",
                "reason": "No human face detected in selfie photo.",
                "is_match": False,
                "match_score": 0.0,
                "cosine_similarity": 0.0
            }

        # Compute 512-D embeddings
        with torch.no_grad():
            emb_id = self.resnet(face_tensor_id.unsqueeze(0).to(self.device))
            emb_selfie = self.resnet(face_tensor_selfie.unsqueeze(0).to(self.device))

            # Normalize
            emb_id = F.normalize(emb_id, p=2, dim=1)
            emb_selfie = F.normalize(emb_selfie, p=2, dim=1)

            # Cosine similarity
            cosine_sim = float(torch.mm(emb_id, emb_selfie.t()).item())

        match_score = round(max(0.0, cosine_sim) * 100.0, 2)
        is_match = bool(cosine_sim >= threshold)
        confidence = "HIGH" if cosine_sim >= 0.75 else ("MEDIUM" if cosine_sim >= 0.65 else "LOW")

        return {
            "status": "VERIFIED" if is_match else "REJECTED",
            "is_match": is_match,
            "match_score": f"{match_score}%",
            "confidence": confidence,
            "cosine_similarity": round(cosine_sim, 4),
            "card_face_crop": card_crop,
            "selfie_face_crop": selfie_crop
        }