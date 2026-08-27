import streamlit as st
import requests

st.set_page_config(page_title="Smart ID Verification Engine", layout="wide", page_icon="🪪")

st.title("🪪 Smart ID Verification & Biometric Match Engine")
st.write("AI Document Intelligence • 1:1 Deep Biometrics (MTCNN + FaceNet) • Checksums")

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Upload ID Document")
    id_file = st.file_uploader("Upload PAN / Aadhaar Card", type=["jpg", "jpeg", "png"], key="id_card")
    if id_file:
        st.image(id_file, caption="Target ID Card", use_column_width=True)

with col2:
    st.subheader("2. Upload Live Selfie")
    selfie_file = st.file_uploader("Upload User Selfie / Portrait", type=["jpg", "jpeg", "png"], key="selfie")
    if selfie_file:
        st.image(selfie_file, caption="Live User Capture", use_column_width=True)

st.markdown("---")

if st.button("🚀 Run Identity Verification Pipeline", type="primary", use_container_width=True):
    if not id_file:
        st.error("Please upload an ID card image.")
    elif not selfie_file:
        # Document Only Mode
        with st.spinner("Processing Document OCR & Quality Checks..."):
            id_bytes = id_file.getvalue()
            res = requests.post(
                "http://127.0.0.1:8000/verify-id",
                files={"file": ("card.jpg", id_bytes, id_file.type)}
            )
            if res.status_code == 200:
                data = res.json()
                st.success(f"Status: **{data.get('status')}**")
                st.json(data)
            else:
                st.error("API error occurred.")
    else:
        # Full 1:1 Biometric Verification Mode
        with st.spinner("Running Deep Biometrics (MTCNN + FaceNet) & Document Extraction..."):
            id_bytes = id_file.getvalue()
            selfie_bytes = selfie_file.getvalue()

            res = requests.post(
                "http://127.0.0.1:8000/verify-and-match",
                files={
                    "id_card": ("id.jpg", id_bytes, id_file.type),
                    "selfie": ("selfie.jpg", selfie_bytes, selfie_file.type)
                }
            )

            if res.status_code == 200:
                data = res.json()
                status = data.get("status")

                if status == "VERIFIED":
                    st.success("## ✅ IDENTITY VERIFIED (Face Match Approved)")
                else:
                    st.error(f"## ❌ IDENTITY REJECTED ({data.get('reason', 'Verification Failed')})")

                # Metrics row
                c1, c2, c3, c4 = st.columns(4)
                bio = data.get("biometric_verification", {})
                ext = data.get("extracted_data", {})

                c1.metric("Biometric Match Score", bio.get("face_match_score", "0%"))
                c2.metric("Cosine Similarity", bio.get("cosine_similarity", 0.0))
                c3.metric("Calculated Age", f"{ext.get('calculated_age', 'N/A')} yrs" if ext.get('calculated_age') else "N/A")
                c4.metric("Document Type", data.get("document_type", "UNKNOWN"))

                st.subheader("Extracted Entity Details")
                st.json(data)
            else:
                st.error(f"Backend Server Error: {res.text}")