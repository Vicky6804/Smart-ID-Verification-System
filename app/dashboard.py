import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

# ==================================================
# PAGE CONFIG
# ==================================================
st.set_page_config(
    page_title="Smart ID Verification Engine",
    layout="wide",
    page_icon="🪪",
)

st.title("🪪 Smart ID Verification Engine")
st.caption(
    "Quality Analysis • Document Classification • "
    "PaddleOCR • Document Validation • Face Verification"
)

# ==================================================
# UPLOAD SECTION
# ==================================================
col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Upload ID Document")
    id_file = st.file_uploader(
        "Aadhaar / PAN / Passport",
        type=["jpg", "jpeg", "png", "tif", "tiff"],
        key="id_card",
    )
    if id_file:
        st.image(id_file, caption="Uploaded ID Document", use_column_width=True)

with col2:
    st.subheader("2. Upload Selfie (Optional)")
    selfie_file = st.file_uploader(
        "Upload selfie for biometric verification",
        type=["jpg", "jpeg", "png"],
        key="selfie",
    )
    if selfie_file:
        st.image(selfie_file, caption="Uploaded Selfie", use_column_width=True)

st.markdown("---")


# ==================================================
# HELPER FUNCTIONS
# ==================================================
def format_percentage(value):
    try:
        return f"{float(value) * 100:.2f}%"
    except (TypeError, ValueError):
        return "N/A"


def show_verification_decision(data):
    decision = data.get("verification_decision", {})
    if not decision:
        return

    st.subheader("Final Verification Decision")
    d1, d2 = st.columns(2)

    d1.metric("Final Status", decision.get("status", "UNKNOWN"))
    d2.metric("Risk Score", decision.get("risk_score", "N/A"))

    reasons = decision.get("reasons", [])
    if reasons:
        st.warning("Reasons: " + ", ".join(reasons))
    else:
        st.success("No major verification risks detected.")


def show_document_validation(data):
    validation = data.get("document_validation", {})
    if not validation:
        return

    st.subheader("Document Validation")
    valid = validation.get("document_valid", False)

    if valid:
        st.success("✅ Document validation passed")
    else:
        st.warning("⚠️ Document validation requires review")

    st.json(validation.get("checks", {}))


# ==================================================
# RUN PIPELINE
# ==================================================
if st.button("🚀 Run Verification Pipeline", type="primary", use_container_width=True):
    if not id_file:
        st.error("Please upload an ID document.")

    # ==================================================
    # DOCUMENT ONLY MODE
    # ==================================================
    elif not selfie_file:
        with st.spinner(
            "Running quality check, classification, OCR and document validation..."
        ):
            try:
                id_bytes = id_file.getvalue()

                response = requests.post(
                    f"{API_URL}/verify-id",
                    files={"file": (id_file.name, id_bytes, id_file.type)},
                    timeout=120,
                )

                if response.status_code != 200:
                    st.error(f"Backend API Error: {response.status_code}")
                else:
                    data = response.json()
                    status = data.get("status", "UNKNOWN")

                    # --------------------------------
                    # STATUS
                    # --------------------------------
                    if status == "APPROVED":
                        st.success("✅ DOCUMENT VERIFIED")
                    elif status == "MANUAL_REVIEW":
                        st.warning("⚠️ MANUAL REVIEW REQUIRED")
                    elif status == "REJECTED":
                        st.error("❌ DOCUMENT REJECTED")
                        if data.get("reason"):
                            st.error(data["reason"])
                    elif status == "SERVER_ERROR":
                        st.error("❌ SERVER ERROR")
                        st.code(data.get("error_detail", ""))
                    else:
                        st.warning(f"Status: {status}")

                    # --------------------------------
                    # CLASSIFICATION
                    # --------------------------------
                    classification = data.get("document_classification", {})
                    checks = data.get("checks", {})

                    st.subheader("Document Analysis")
                    c1, c2, c3, c4 = st.columns(4)

                    c1.metric("Document Type", classification.get("type", "UNKNOWN"))
                    c2.metric(
                        "Classification Confidence",
                        format_percentage(classification.get("confidence")),
                    )
                    c3.metric(
                        "OCR / ID Extraction",
                        "PASS" if checks.get("id_number_found") else "FAIL",
                    )
                    c4.metric(
                        "Image Quality",
                        "PASS" if checks.get("quality_passed") else "FAIL",
                    )

                    # --------------------------------
                    # EXTRACTED INFORMATION
                    # --------------------------------
                    st.subheader("Extracted Information")
                    st.json(data.get("extracted_data", {}))

                    # --------------------------------
                    # DOCUMENT VALIDATION
                    # --------------------------------
                    show_document_validation(data)

                    # --------------------------------
                    # VERIFICATION ENGINE
                    # --------------------------------
                    show_verification_decision(data)

                    # --------------------------------
                    # QUALITY METRICS
                    # --------------------------------
                    st.subheader("Quality Metrics")
                    st.json(data.get("quality_metrics", {}))

                    # --------------------------------
                    # DEBUG
                    # --------------------------------
                    with st.expander("View Full Verification Result"):
                        st.json(data)

                    with st.expander("View Raw OCR Text"):
                        st.text(data.get("raw_text_detected", ""))

            except requests.exceptions.RequestException as e:
                st.error(f"Cannot connect to backend: {e}")

    # ==================================================
    # DOCUMENT + SELFIE MODE
    # ==================================================
    else:
        with st.spinner(
            "Running document verification and biometric face matching..."
        ):
            try:
                id_bytes = id_file.getvalue()
                selfie_bytes = selfie_file.getvalue()

                response = requests.post(
                    f"{API_URL}/verify-and-match",
                    files={
                        "id_card": (id_file.name, id_bytes, id_file.type),
                        "selfie": (selfie_file.name, selfie_bytes, selfie_file.type),
                    },
                    timeout=120,
                )

                if response.status_code != 200:
                    st.error(f"Backend Server Error: {response.text}")
                else:
                    data = response.json()
                    status = data.get("status", "UNKNOWN")

                    # --------------------------------
                    # FINAL STATUS
                    # --------------------------------
                    if status == "VERIFIED":
                        st.success("✅ IDENTITY VERIFIED")
                    elif status == "MANUAL_REVIEW":
                        st.warning("⚠️ MANUAL REVIEW REQUIRED")
                    elif status == "REJECTED":
                        st.error("❌ IDENTITY REJECTED")
                        if data.get("reason"):
                            st.error(data["reason"])
                    elif status == "SERVER_ERROR":
                        st.error("❌ SERVER ERROR")
                        st.code(data.get("error_detail", ""))
                    else:
                        st.warning(f"Status: {status}")

                    # --------------------------------
                    # DATA & METRICS
                    # --------------------------------
                    biometric = data.get("biometric_verification", {})
                    classification = data.get("document_classification", {})

                    st.subheader("Verification Overview")
                    c1, c2, c3, c4 = st.columns(4)

                    c1.metric("Document Type", classification.get("type", "UNKNOWN"))
                    c2.metric(
                        "Classification Confidence",
                        format_percentage(classification.get("confidence")),
                    )
                    c3.metric(
                        "Face Match Score",
                        biometric.get("face_match_score", "N/A"),
                    )
                    c4.metric(
                        "Cosine Similarity",
                        biometric.get("cosine_similarity", "N/A"),
                    )

                    # --------------------------------
                    # EXTRACTED DOCUMENT INFORMATION
                    # --------------------------------
                    st.subheader("Extracted Document Information")
                    st.json(data.get("extracted_data", {}))

                    # --------------------------------
                    # DOCUMENT VALIDATION
                    # --------------------------------
                    show_document_validation(data)

                    # --------------------------------
                    # VERIFICATION CHECKS
                    # --------------------------------
                    st.subheader("Verification Checks")
                    st.json(data.get("checks", {}))

                    # --------------------------------
                    # BIOMETRIC RESULTS
                    # --------------------------------
                    st.subheader("Biometric Verification")
                    st.json(biometric)

                    # --------------------------------
                    # FINAL RISK DECISION
                    # --------------------------------
                    show_verification_decision(data)

                    # --------------------------------
                    # QUALITY
                    # --------------------------------
                    st.subheader("Quality Metrics")
                    st.json(data.get("quality_metrics", {}))

                    # --------------------------------
                    # FULL API RESPONSE
                    # --------------------------------
                    with st.expander("View Full API Response"):
                        st.json(data)

            except requests.exceptions.RequestException as e:
                st.error(f"Cannot connect to backend: {e}")