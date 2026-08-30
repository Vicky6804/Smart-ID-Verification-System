import cv2
import torch
import torch.nn as nn

from PIL import Image
from torchvision import transforms
from torchvision.models import efficientnet_b0


class DocumentClassifier:

    def __init__(
        self,
        model_path: str,
        confidence_threshold: float = 0.55
    ):

        self.device = (
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        )

        # IMPORTANT:
        # Must match training class order
        self.class_names = [
            "AADHAAR",
            "PAN",
            "PASSPORT"
        ]

        # Create EfficientNet architecture
        self.model = efficientnet_b0(weights=None)

        # 3 document classes
        self.model.classifier[1] = nn.Linear(
            self.model.classifier[1].in_features,
            3
        )

        # Load trained weights
        self.model.load_state_dict(
            torch.load(
                model_path,
                map_location=self.device
            )
        )

        self.model.to(self.device)

        self.model.eval()

        self.confidence_threshold = confidence_threshold

        # Same preprocessing used during training
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),

            transforms.ToTensor(),

            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])


    def classify(self, image_cv):

        # OpenCV = BGR
        # PIL/model expects RGB
        rgb = cv2.cvtColor(
            image_cv,
            cv2.COLOR_BGR2RGB
        )

        pil_image = Image.fromarray(rgb)

        image_tensor = self.transform(
            pil_image
        )

        # [3,224,224]
        # →
        # [1,3,224,224]
        image_tensor = (
            image_tensor
            .unsqueeze(0)
            .to(self.device)
        )

        with torch.no_grad():

            outputs = self.model(
                image_tensor
            )

            probabilities = torch.softmax(
                outputs,
                dim=1
            )

            confidence, predicted = torch.max(
                probabilities,
                dim=1
            )

        predicted_index = predicted.item()

        confidence_value = confidence.item()

        document_type = self.class_names[
            predicted_index
        ]

        all_probabilities = {
            self.class_names[i]:
                round(
                    probabilities[0][i].item(),
                    4
                )
            for i in range(
                len(self.class_names)
            )
        }

        return {
            "document_type": document_type,
            "confidence": round(
                confidence_value,
                4
            ),
            "is_confident":
                confidence_value
                >= self.confidence_threshold,

            "probabilities":
                all_probabilities
        }