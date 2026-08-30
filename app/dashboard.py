import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Smart ID Verification Engine",
    layout="wide",
    page_icon="🪪"
)

st.title("🪪 Smart ID Verification Engine")

st.caption(
    "Document Detection • Document Classification • OCR • "
    "Face Verification • Quality Analysis"
)

# --------------------------------------------------
# Upload Section
# --------------------------------------------------

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Upload ID Document")

    id_file = st.file_uploader(
        "Aadhaar / PAN / Passport / Driving License",
        type=["jpg", "jpeg", "png", "tif", "tiff"],
        key="id_card"
    )

    if id_file:
        st.image(
            id_file,
            caption="Uploaded ID Document",
            use_column_width=True
        )


with col2:
    st.subheader("2. Upload Selfie (Optional)")

    selfie_file = st.file_uploader(
        "Upload selfie for biometric verification",
        type=["jpg", "jpeg", "png"],
        key="selfie"
    )

    if selfie_file:
        st.image(
            selfie_file,
            caption="Uploaded Selfie",
            use_column_width=True
        )


st.markdown("---")


# --------------------------------------------------
# Run Pipeline
# --------------------------------------------------

if st.button(
    "🚀 Run Verification Pipeline",
    type="primary",
    use_container_width=True
):

    if not id_file:
        st.error("Please upload an ID document.")

    # ==================================================
    # DOCUMENT-ONLY MODE
    # ==================================================

    elif not selfie_file:

        with st.spinner(
            "Running quality check, document detection, classification and OCR..."
        ):

            id_bytes = id_file.getvalue()

            try:
                res = requests.post(
                    f"{API_URL}/verify-id",
                    files={
                        "file": (
                            id_file.name,
                            id_bytes,
                            id_file.type
                        )
                    },
                    timeout=120
                )

                if res.status_code == 200:

                    data = res.json()

                    status = data.get("status", "UNKNOWN")

                    if status == "APPROVED":
                        st.success("✅ DOCUMENT VERIFIED")

                    elif status == "MANUAL_REVIEW":
                        st.warning("⚠️ MANUAL REVIEW REQUIRED")

                    else:
                        st.error(
                            f"❌ DOCUMENT REJECTED: "
                            f"{data.get('reason', 'Verification failed')}"
                        )

                    # -------------------------------
                    # Document Metrics
                    # -------------------------------

                    st.subheader("Document Analysis")

                    c1, c2, c3, c4 = st.columns(4)

                    c1.metric(
                        "Document Type",
                        data.get("document_type", "UNKNOWN")
                    )

                    c2.metric(
                        "Detection Confidence",
                        data.get(
                            "document_detection",
                            {}
                        ).get(
                            "confidence",
                            "N/A"
                        )
                    )

                    c3.metric(
                        "OCR Status",
                        "PASS"
                        if data.get(
                            "checks",
                            {}
                        ).get("id_pattern_valid")
                        else "FAIL"
                    )

                    c4.metric(
                        "Quality",
                        "PASS"
                        if data.get(
                            "checks",
                            {}
                        ).get("quality_passed")
                        else "FAIL"
                    )

                    # -------------------------------
                    # Extracted Fields
                    # -------------------------------

                    st.subheader("Extracted Information")

                    extracted = data.get("extracted_data", {})

                    st.json(extracted)

                    # -------------------------------
                    # Full Debug Information
                    # -------------------------------

                    with st.expander("View Full Verification Result"):
                        st.json(data)

                else:
                    st.error(
                        f"Backend API Error: {res.status_code}"
                    )

            except requests.exceptions.RequestException as e:
                st.error(f"Cannot connect to backend: {e}")


    # ==================================================
    # FULL ID + SELFIE MODE
    # ==================================================

    else:

        with st.spinner(
            "Running document verification and biometric face matching..."
        ):

            id_bytes = id_file.getvalue()
            selfie_bytes = selfie_file.getvalue()

            try:

                res = requests.post(
                    f"{API_URL}/verify-and-match",
                    files={
                        "id_card": (
                            id_file.name,
                            id_bytes,
                            id_file.type
                        ),

                        "selfie": (
                            selfie_file.name,
                            selfie_bytes,
                            selfie_file.type
                        )
                    },
                    timeout=120
                )

                if res.status_code == 200:

                    data = res.json()

                    status = data.get("status")

                    if status == "VERIFIED":

                        st.success(
                            "✅ IDENTITY VERIFIED"
                        )

                    elif status == "MANUAL_REVIEW":

                        st.warning(
                            "⚠️ MANUAL REVIEW REQUIRED"
                        )

                    else:

                        st.error(
                            f"❌ VERIFICATION FAILED: "
                            f"{data.get('reason', 'Unknown reason')}"
                        )

                    # --------------------------------------------------
                    # Metrics
                    # --------------------------------------------------

                    biometric = data.get(
                        "biometric_verification",
                        {}
                    )

                    detection = data.get(
                        "document_detection",
                        {}
                    )

                    c1, c2, c3, c4 = st.columns(4)

                    c1.metric(
                        "Document",
                        data.get(
                            "document_type",
                            "UNKNOWN"
                        )
                    )

                    c2.metric(
                        "Detection Confidence",
                        detection.get(
                            "confidence",
                            "N/A"
                        )
                    )

                    c3.metric(
                        "Face Match",
                        biometric.get(
                            "face_match_score",
                            "N/A"
                        )
                    )

                    c4.metric(
                        "Cosine Similarity",
                        biometric.get(
                            "cosine_similarity",
                            "N/A"
                        )
                    )

                    # --------------------------------------------------
                    # Extracted Fields
                    # --------------------------------------------------

                    st.subheader(
                        "Extracted Document Information"
                    )

                    st.json(
                        data.get(
                            "extracted_data",
                            {}
                        )
                    )

                    # --------------------------------------------------
                    # Verification checks
                    # --------------------------------------------------

                    st.subheader("Verification Checks")

                    st.json(
                        data.get(
                            "checks",
                            {}
                        )
                    )

                    # --------------------------------------------------
                    # Debug data
                    # --------------------------------------------------

                    with st.expander(
                        "View Full API Response"
                    ):
                        st.json(data)

                else:

                    st.error(
                        f"Backend Server Error: {res.text}"
                    )

            except requests.exceptions.RequestException as e:

                st.error(
                    f"Cannot connect to backend: {e}"
                )