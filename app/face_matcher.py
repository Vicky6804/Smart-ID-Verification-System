import cv2
import numpy as np
import torch
import torch.nn.functional as F
from facenet_pytorch import InceptionResnetV1
from PIL import Image
import torchvision.transforms as transforms


class FaceMatcher:
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Load Pretrained InceptionResnetV1 trained on VGGFace2 (3.3M human face identities)
        print("Loading Pretrained FaceNet (VGGFace2) Biometric Model...")
        self.model = InceptionResnetV1(pretrained='vggface2').eval().to(self.device)

        # Standard FaceNet input preprocessing
        self.transform = transforms.Compose([
            transforms.Resize((160, 160)),
            transforms.ToTensor(),
            # FaceNet standard normalization: (x - 127.5) / 128.0
            transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
        ])

    def get_embedding(self, face_crop_cv: np.ndarray) -> torch.Tensor:
        """Extracts a 512-dimensional facial identity embedding vector."""
        face_rgb = cv2.cvtColor(face_crop_cv, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(face_rgb)
        tensor = self.transform(pil_img).unsqueeze(0).to(self.device)

        with torch.no_grad():
            # Generate 512-D identity vector
            embedding = self.model(tensor)
            # L2 normalize
            embedding = F.normalize(embedding, p=2, dim=1)

        return embedding

    def compare_faces(self, card_face: np.ndarray, selfie_face: np.ndarray, threshold: float = 0.65) -> dict:
        """
        Calculates Biometric Distance:
        - Cosine Similarity > 0.65  ==> SAME PERSON (VERIFIED)
        - Cosine Similarity < 0.40  ==> DIFFERENT PERSON (REJECTED)
        """
        if card_face is None or selfie_face is None:
            return {
                "match_score": 0.0,
                "is_match": False,
                "confidence": "LOW",
                "cosine_similarity": 0.0
            }

        emb1 = self.get_embedding(card_face)
        emb2 = self.get_embedding(selfie_face)

        # Calculate exact Cosine Similarity
        cosine_sim = float(torch.mm(emb1, emb2.t()).item())
        
        # Scale to clean readable percentage (0% to 100%)
        match_score = round(max(0.0, cosine_sim) * 100.0, 2)
        is_match = bool(cosine_sim >= threshold)

        confidence = "HIGH" if cosine_sim >= 0.75 else ("MEDIUM" if cosine_sim >= 0.65 else "LOW")

        return {
            "match_score": match_score,
            "is_match": is_match,
            "confidence": confidence,
            "cosine_similarity": round(cosine_sim, 4)
        }