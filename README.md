# 🪪 Smart ID Card Verification & Document Intelligence Engine

An end-to-end, production-grade identity verification microservice built with **FastAPI**, **OpenCV**, and **Deep Learning OCR (EasyOCR)**. 

This engine simulates the core automated document verification pipelines used by identity intelligence companies (like Onfido, and Jumio) to validate Indian identity documents (PAN Card, Aadhaar Card), filter poor quality captures, extract structured entities, and isolate portrait photos.

---

## 📌 Pipeline Architecture

[ Upload ID Image ]
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│  STAGE 1: Image Quality Assessment (IQA Gatekeeper) │
│  - Blur Detection: Laplacian Variance (∇²I)         │
│  - Glare Detection: Saturated Pixel Ratio           │
│  - Illumination Check: Mean Grayscale Luminance     │
└─────────────────────────┬───────────────────────────┘
                          │ Passed Quality
                          ▼
┌─────────────────────────────────────────────────────┐
│  STAGE 2: Deep Learning OCR Engine                  │
│  - Text Detection: CRAFT Neural Network             │
│  - Text Recognition: CRNN + CTC Sequence Decoder    │
└─────────────────────────┬───────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│  STAGE 3: Entity Extraction & Disambiguation        │
│  - Document Type Classifier (PAN / Aadhaar)         │
│  - OCR Character Disambiguation (e.g., O↔0, Z↔2)    │
│  - Regex Parsing: ID Numbers, Dates of Birth        │
└─────────────────────────┬───────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│  STAGE 4: Card Portrait / Face Extraction           │
│  - Viola-Jones Cascade Classifier for Portrait ROI  │
└─────────────────────────┬───────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│  STAGE 5: Decision Engine & JSON Response           │
│  - Outputs: APPROVED / MANUAL_REVIEW / REJECTED     │
└─────────────────────────────────────────────────────┘

---

## ✨ Key Features

- **Automated Image Quality Assessment (IQA)**: Rejects low-quality, blurry, washed-out, or flash-glared images early to save compute and prevent false OCR extractions.
- **Deep Learning OCR**: Uses CRAFT (Character Region Awareness for Text Detection) and CRNN for text reading across variable orientations and fonts.
- **Context-Aware Character Disambiguation**: Solves common OCR character confusion (e.g., auto-resolving `BNZPMZSOIF` $\rightarrow$ `BNZPM2501F` based on Indian PAN structural grammar: `[A-Z]{5}[0-9]{4}[A-Z]`).
- **Portrait Isolation**: Automatically detects and extracts the cardholder’s portrait for downstream 1:1 biometric face matching.
- **FastAPI Microservice**: High-throughput asynchronous REST API with auto-generated interactive OpenAPI/Swagger documentation.

---

## 🛠️ Tech Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/)
- **Computer Vision & Image Processing**: [OpenCV (cv2)](https://opencv.org/) + [NumPy](https://numpy.org/)
- **Deep Learning OCR**: [EasyOCR](https://github.com/JaidedAI/EasyOCR) (PyTorch backend)
- **Data Validation & Typing**: [Pydantic](https://docs.pydantic.dev/)

---

## 📂 Project Structure

```bash
Smart-ID-Verification-System/
│
├── app/
│   ├── __init__.py
│   ├── quality_check.py      # Blur, glare, and darkness evaluation algorithms
│   ├── ocr_engine.py         # EasyOCR integration, regex parsing & PAN disambiguation
│   ├── face_extractor.py     # Portrait detection and ROI extraction
│   └── main.py               # FastAPI application and endpoint orchestrator
│
├── data/
│   └── samples/              # Sample test identity cards
│
├── requirements.txt          # Python dependencies
└── README.md                 # Project documentation