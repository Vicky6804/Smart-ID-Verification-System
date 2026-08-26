import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models
import torchvision.transforms as transforms


class FaceMatcher:
    def __init__(self):
        # Load lightweight Deep Feature Extractor
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Load pretrained backbone (weights download automatically once)
        weights = models.MobileNet_V3_Small_Weights.DEFAULT
        backbone = models.mobilenet_v3_small(weights=weights)
        
        # Extract features before classification layer
        self.feature_extractor = backbone.features
        self.pool = nn.AdaptiveAvgPool2d((1, 1))
        self.feature_extractor.to(self.device)
        self.feature_extractor.eval()

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((160, 160)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def get_deep_embedding(self, face_cv: np.ndarray) -> torch.Tensor:
        """Converts face crop into a normalized 576-dimensional deep feature vector."""
        face_rgb = cv2.cvtColor(face_cv, cv2.COLOR_BGR2RGB)
        tensor = self.transform(face_rgb).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            features = self.feature_extractor(tensor)
            pooled = self.pool(features).flatten(1)
            # L2 Normalization
            embedding = F.normalize(pooled, p=2, dim=1)
        return embedding

    def compare_faces(self, card_face: np.ndarray, selfie_face: np.ndarray, threshold: float = 0.72) -> dict:
        """Compares card portrait against selfie photo using Deep Cosine Distance."""
        if card_face is None or selfie_face is None:
            return {
                "match_score": 0.0,
                "is_match": False,
                "confidence": "LOW",
                "cosine_distance": 1.0
            }

        emb1 = self.get_deep_embedding(card_face)
        emb2 = self.get_deep_embedding(selfie_face)

        # Compute Cosine Similarity (-1.0 to 1.0)
        cosine_sim = float(torch.mm(emb1, emb2.t()).item())
        
        # Calibrate score to 0% - 100%
        match_score = round(max(0.0, cosine_sim) * 100.0, 2)
        is_match = bool(cosine_sim >= threshold)

        confidence = "HIGH" if cosine_sim >= 0.80 else ("MEDIUM" if cosine_sim >= 0.72 else "LOW")

        return {
            "match_score": match_score,
            "is_match": is_match,
            "confidence": confidence,
            "cosine_similarity": round(cosine_sim, 4)
        }