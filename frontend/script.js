const API_URL = "http://127.0.0.1:8000";
const documentInput = document.getElementById("documentInput");
const faceInput = document.getElementById("faceInput");
const documentName = document.getElementById("documentName");
const faceName = document.getElementById("faceName");
const verifyButton = document.getElementById("verifyButton");
const loading = document.getElementById("loading");
const errorMessage = document.getElementById("errorMessage");
const results = document.getElementById("results");
/* -----------------------------------------
   FILE SELECTION
----------------------------------------- */
documentInput.addEventListener("change", () => {
    if (documentInput.files.length > 0) {
        documentName.textContent =
            documentInput.files[0].name;
    } else {
        documentName.textContent =
            "No document selected";
    }
});
faceInput.addEventListener("change", () => {
    if (faceInput.files.length > 0) {
        faceName.textContent =
            faceInput.files[0].name;
    } else {
        faceName.textContent =
            "No photograph selected";
    }

});
/* -----------------------------------------
   VERIFY
----------------------------------------- */
verifyButton.addEventListener("click", async () => {
    hideError();
    if (!documentInput.files.length) {
        showError("Please select an identity document.");
        return;
    }
    if (!faceInput.files.length) {
        showError("Please select a face photograph.");
        return;
    }
    const formData = new FormData();
    formData.append(
        "document",
        documentInput.files[0]
    );
    formData.append(
        "face_image",
        faceInput.files[0]
    );
    verifyButton.disabled = true;
    loading.classList.remove("hidden");
    results.classList.add("hidden");
    try {
        const response = await fetch(
            `${API_URL}/verify`,
            {
                method: "POST",
                body: formData
            }
        );
        const data = await response.json();
        if (!response.ok) {
            throw new Error(
                data.detail ||
                "Verification failed."
            );
        }
        displayResults(data);
    } catch (error) {
        console.error(error);
        showError(
            error.message ||
            "Could not connect to the verification server."
        );
    } finally {
        verifyButton.disabled = false;
        loading.classList.add("hidden");
    }
});
/* -----------------------------------------
   DISPLAY RESULTS
----------------------------------------- */
function displayResults(data) {
    results.classList.remove("hidden");
    /* FACE */
    const face = data.face_verification;
    if (face) {
        document.getElementById("matchResult")
            .textContent =
            face.match ? "MATCH" : "NO MATCH";
        document.getElementById("similarityResult")
            .textContent =
            Number(face.similarity).toFixed(3);

    }
    /* TAMPERING */
    if (data.tampering_detection) {
        document.getElementById("tamperingResult")
            .textContent =
            data.tampering_detection.status ||
            "Pending";
    }
    /* OCR */
    const ocr = data.ocr;
    if (ocr && ocr.fields) {
        const fields = ocr.fields;
        setField(
            "nameField",
            fields.name
        );
        setField(
            "dobField",
            fields.date_of_birth
        );
        setField(
            "genderField",
            fields.gender
        );
        setField(
            "nationalityField",
            fields.nationality
        );
        setField(
            "addressField",
            fields.address
        );
        setField(
            "phoneField",
            fields.phone_number
        );

    }
    /* RAW OCR */
    if (ocr) {
        document.getElementById("rawOcr")
            .textContent =
            ocr.text || "No OCR text detected.";
    }
    results.scrollIntoView({
        behavior: "smooth"
    });
}
/* -----------------------------------------
   FIELD HELPER
----------------------------------------- */
function setField(elementId, value) {
    document.getElementById(elementId)
        .textContent =
        value !== null &&
        value !== undefined &&
        value !== ""
            ? value
            : "Not detected";
}
/* -----------------------------------------
   ERROR
----------------------------------------- */
function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.remove("hidden");
}
function hideError() {
    errorMessage.classList.add("hidden");
}