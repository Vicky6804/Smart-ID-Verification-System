# 🪪 Smart ID Verification System

An end-to-end AI-powered identity verification system for analyzing identity documents, extracting structured information, validating document fields, and performing biometric face verification.

The project is inspired by real-world KYC / Identity Verification pipelines used by companies working in document verification, onboarding, fraud prevention, and biometric authentication.

---

## 🎯 Objective

The system accepts an identity document such as:

- Aadhaar Card
- PAN Card
- Indian Passport

and optionally a selfie.

It performs:

1. Image quality analysis
2. Document classification
3. OCR
4. Document-specific field extraction
5. Document validation
6. Face detection
7. Face verification
8. Risk-based verification decision

---

# 🏗️ System Architecture

```text
                ID Document
                     │
                     ▼
             ┌───────────────┐
             │ Quality Check │
             └───────┬───────┘
                     │
                     ▼
          ┌─────────────────────┐
          │ Document Classifier │
          │   EfficientNet-B0   │
          └──────────┬──────────┘
                     │
         ┌───────────┼───────────┐
         ▼           ▼           ▼
      Aadhaar       PAN       Passport
         │           │           │
         └───────────┼───────────┘
                     ▼
               ┌───────────┐
               │ PaddleOCR │
               └─────┬─────┘
                     │
                     ▼
          Document-specific Parser
                     │
          ┌──────────┼──────────┐
          ▼          ▼          ▼
       Aadhaar      PAN      Passport
        Parser     Parser      Parser
                     │
                     ▼
             Document Validator
                     │
                     ▼
                 ID Fields
                     │
                     │
          ID Face    │     Selfie
              │      │       │
              └──────┼───────┘
                     ▼
                Face Matching
             MTCNN + FaceNet
              (temporary)
                     │
                     ▼
            Verification Engine
                     │
          ┌──────────┼───────────┐
          ▼          ▼           ▼
       VERIFIED   REVIEW      REJECTED
```

---

# ✅ Implemented Modules

## 1. Image Quality Check

Implemented using **OpenCV**.

Checks:

- Blur
- Brightness / low-light
- Glare

### Blur Detection

Uses variance of Laplacian:

```python
cv2.Laplacian(gray, cv2.CV_64F).var()
```

A low variance generally indicates a blurry image.

### Output Example

```json
{
    "blur_score": 185.32,
    "is_blurred": false,
    "glare_ratio": 0.021,
    "has_glare": false,
    "brightness": 128.45,
    "is_too_dark": false
}
```

---

# 2. Document Classification

### Model

**EfficientNet-B0**

The model uses ImageNet pretrained weights and is fine-tuned using transfer learning.

### Current Classes

```text
0 → Aadhaar
1 → PAN
2 → Passport
```

Driving License support is planned.

### Training Dataset

Approximately:

| Document | Images |
|---|---:|
| Aadhaar | 588 |
| PAN | 667 |
| Passport | 600 |

Dataset split:

```text
70% Train
15% Validation
15% Test
```

### Training Configuration

```text
Model         : EfficientNet-B0
Image Size    : 224 × 224
Optimizer     : AdamW
Loss          : CrossEntropyLoss
Epochs        : 20
Learning Rate : 0.0001
```

Training also uses:

- Random rotation
- Brightness augmentation
- Contrast augmentation
- ImageNet normalization

### Model Output

```json
{
    "document_type": "PAN",
    "confidence": 0.91,
    "is_confident": true,
    "probabilities": {
        "AADHAAR": 0.04,
        "PAN": 0.91,
        "PASSPORT": 0.05
    }
}
```

---

# 3. OCR Engine

OCR is implemented using:

**PaddleOCR**

Earlier versions of the project used EasyOCR, but PaddleOCR was selected for the current pipeline.

The OCR engine performs:

```text
Document Image
       ↓
Text Detection
       ↓
Text Recognition
       ↓
Text + Confidence + Bounding Box
```

Example:

```json
{
    "text": "ABCDE1234F",
    "confidence": 0.99,
    "box": [140, 90, 330, 125]
}
```

---

# 4. Document-Specific Parsing

Instead of using one generic parser for every ID type, the system uses separate parsers.

```text
app/parsers/

├── aadhaar_parser.py
├── pan_parser.py
└── passport_parser.py
```

## PAN Parser

Extracts:

- PAN number
- Name
- Father's name
- Date of birth

PAN format validation:

```text
ABCDE1234F
```

Pattern:

```regex
[A-Z]{5}[0-9]{4}[A-Z]
```

---

## Aadhaar Parser

Extracts:

- Aadhaar number
- Name
- DOB
- Year of birth
- Gender

Aadhaar format:

```text
XXXX XXXX XXXX
```

The parser handles OCR output with different spacing and layouts.

---

## Passport Parser

Extracts:

- Passport number
- Name
- Surname
- Given names
- Nationality
- Date of birth
- Gender
- Expiry date
- MRZ

The passport parser primarily uses the:

**Machine Readable Zone (MRZ)**

because it provides structured machine-readable identity information.

---

# 5. Document Validation

After OCR, extracted values are not immediately trusted.

A separate validation layer verifies them.

```text
OCR
 ↓
Parser
 ↓
Validator
```

Validators:

```text
app/validators/

├── pan_validator.py
├── aadhaar_validator.py
├── passport_validator.py
└── document_validator.py
```

## PAN Validation

Checks:

- PAN structure
- Holder type character
- Required fields

---

## Aadhaar Validation

Checks:

- 12-digit format
- Required fields
- Verhoeff checksum

This helps detect invalid Aadhaar numbers even when they have 12 digits.

---

## Passport Validation

Uses MRZ information to verify:

- Passport number checksum
- Date-of-birth checksum
- Expiry-date checksum
- MRZ composite checksum
- Passport expiry

---

# 6. Face Verification

### Current Implementation

```text
MTCNN
  ↓
Face Detection + Alignment
  ↓
FaceNet
  ↓
Face Embedding
  ↓
Cosine Similarity
  ↓
MATCH / NO MATCH
```

The system compares:

```text
Face from ID document
        VS
Uploaded selfie
```

Example output:

```json
{
    "face_match_score": "82.41%",
    "cosine_similarity": 0.8241,
    "is_same_person": true
}
```

### Planned Upgrade

The current MTCNN + FaceNet pipeline will be replaced with:

```text
SCRFD + ArcFace
```

using InsightFace.

This will provide a stronger modern face-detection and recognition pipeline.

---

# 7. Verification / Risk Engine

The system contains a separate decision engine instead of directly approving documents inside the API.

Inputs include:

```text
Image Quality
Document Classification
Document Validation
ID Number Extraction
Face Verification
```

Possible decisions:

```text
VERIFIED
APPROVED
MANUAL_REVIEW
REJECTED
```

Example:

```json
{
    "status": "MANUAL_REVIEW",
    "risk_score": 0.45,
    "reasons": [
        "Document validation failed"
    ]
}
```

Critical failures such as biometric face mismatch result in rejection.

---

# ⚠️ Document Detection — Experimental

A custom document detector was trained using:

**YOLO26 + MIDV-500**

MIDV-500 ground-truth quadrilateral annotations were converted into YOLO bounding-box format.

Training dataset:

```text
Train : ~1750 images
Val   : ~500 images
Test  : ~250 images
```

Test results were approximately:

```text
Precision    : 99.5%
Recall       : 98.5%
mAP@50       : 99.0%
mAP@50-95    : 96.5%
```

However, testing on external real-world images showed poor domain generalization.

Because of this, document detection is currently **disabled in the main verification pipeline**.

This is intentional rather than allowing an unreliable model to affect the final verification process.

### Planned Improvement

The detector will be retrained using more diverse images containing:

- Indian IDs
- Different backgrounds
- Mobile camera images
- Perspective distortion
- Documents held in hand
- Different distances
- Different lighting
- Partial occlusion

---

# 🌐 Backend

Backend framework:

**FastAPI**

Main endpoints:

## Document Verification

```http
POST /verify-id
```

Input:

```text
ID document
```

Pipeline:

```text
Quality
→ Classification
→ OCR
→ Parser
→ Validation
→ Decision
```

---

## Identity Verification

```http
POST /verify-and-match
```

Input:

```text
ID Document
+
Selfie
```

Pipeline:

```text
Quality
→ Classification
→ OCR
→ Parsing
→ Document Validation
→ Face Matching
→ Verification Engine
```

---

# 🖥️ Frontend

The project includes a **Streamlit dashboard**.

Users can:

- Upload ID documents
- Upload selfies
- Run verification
- View classification confidence
- View OCR-extracted fields
- View validation checks
- View face-match scores
- View risk score
- View final verification decision

Run using:

```bash
streamlit run app/dashboard.py
```

---

# 📂 Project Structure

```text
Smart ID Verification System/

├── app/
│   ├── main.py
│   ├── dashboard.py
│   │
│   ├── quality_check.py
│   ├── document_detector.py
│   ├── document_classifier.py
│   ├── ocr_engine.py
│   ├── document_parser.py
│   │
│   ├── face_matcher.py
│   │
│   ├── verification_engine.py
│   │
│   ├── parsers/
│   │   ├── aadhaar_parser.py
│   │   ├── pan_parser.py
│   │   └── passport_parser.py
│   │
│   └── validators/
│       ├── aadhaar_validator.py
│       ├── pan_validator.py
│       ├── passport_validator.py
│       └── document_validator.py
│
├── models/
│   ├── best_document_classifier.pth
│   └── document_detect.pt
│
├── tests/
│   ├── test_ocr.py
│   └── test_parser.py
│
├── data/
│
├── requirements.txt
└── README.md
```

---

# 🧠 Machine Learning / Deep Learning Used

| Module | Technique |
|---|---|
| Quality Analysis | Traditional Computer Vision |
| Document Detection | YOLO Object Detection |
| Document Classification | EfficientNet-B0 |
| OCR | PaddleOCR |
| Face Detection | MTCNN |
| Face Recognition | FaceNet |
| Face Similarity | Cosine Similarity |
| Document Validation | Rules + Checksums |
| Decision Engine | Risk-based rules |

This project therefore combines:

```text
Computer Vision
+
Deep Learning
+
Transfer Learning
+
OCR
+
Biometrics
+
Backend Engineering
```

---

# 🚧 Remaining Work

## High Priority

### 1. SCRFD + ArcFace

Replace:

```text
MTCNN + FaceNet
```

with:

```text
SCRFD + ArcFace
```

---

### 2. Liveness / Anti-Spoofing

Detect attempts using:

- Printed photographs
- Mobile screen photos
- Replay attacks
- Fake/selfie spoof images

Planned pipeline:

```text
Selfie
 ↓
Face Detection
 ↓
Anti-Spoofing Model
 ↓
REAL / SPOOF
```

---

### 3. End-to-End Evaluation

Test the complete system using:

- Valid ID + correct selfie
- Valid ID + wrong selfie
- Blurry documents
- Low-light documents
- Invalid document numbers
- Incorrect Aadhaar checksum
- Expired passport
- Unsupported images

---

## Medium Priority

### 4. Improve YOLO Document Detector

Current model performs well on MIDV-500 but needs better domain generalization.

---

### 5. Driving License Support

Add:

```text
DRIVING_LICENSE
```

to EfficientNet and implement:

```text
DrivingLicenseParser
DrivingLicenseValidator
```

---

### 6. Fraud / Tampering Detection

Future checks include:

- OCR vs MRZ consistency
- QR data vs printed data consistency
- Duplicate document detection
- Image manipulation indicators
- Document-template consistency

---

# 🔮 Final Target Architecture

```text
                 Upload ID
                     ↓
               Quality Check
                     ↓
             Document Detection
                     ↓
          Document Classification
                     ↓
                PaddleOCR
                     ↓
              Field Parsing
                     ↓
           Document Validation
                     ↓
              Fraud Checks
                     ↓
ID Face → SCRFD → ArcFace
                       ↘
                         Face Match
                       ↗
Selfie → Liveness → SCRFD → ArcFace
                     ↓
              Risk Engine
                     ↓
        VERIFIED / REVIEW / REJECTED
```

---

# 🛠️ Technologies

- Python
- PyTorch
- Torchvision
- EfficientNet
- YOLO
- OpenCV
- PaddleOCR
- NumPy
- FastAPI
- Uvicorn
- Streamlit
- MTCNN
- FaceNet
- InsightFace *(planned)*
- SCRFD *(planned)*
- ArcFace *(planned)*

---

# ⚠️ Disclaimer

This project is built for educational, research, portfolio, and interview demonstration purposes.

It should not be treated as a production KYC system or used for real identity-verification decisions without significantly more security testing, dataset evaluation, privacy controls, threshold calibration, regulatory compliance, and fraud analysis.
