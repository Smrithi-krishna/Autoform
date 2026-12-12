import { useState } from "react";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const MAX_FILE_SIZE = 10 * 1024 * 1024;

function uploadPdf(endpoint, file, onProgress) {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open("POST", `${API_BASE_URL}${endpoint}`);
    request.responseType = "json";

    request.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    });

    request.addEventListener("load", () => {
      const body = request.response;
      if (request.status >= 200 && request.status < 300 && body?.success) {
        resolve(body.data);
        return;
      }
      reject(
        new Error(
          body?.error?.message ||
            "The document could not be processed. Please try again.",
        ),
      );
    });

    request.addEventListener("error", () => {
      reject(
        new Error("Could not reach FormBridge. Check that the backend is running."),
      );
    });

    const formData = new FormData();
    formData.append("file", file);
    request.send(formData);
  });
}

function DocumentUploader({
  title,
  description,
  endpoint,
  required,
  onReadyChange,
}) {
  const [document, setDocument] = useState(null);
  const [status, setStatus] = useState("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");

  async function handleFile(file) {
    onReadyChange?.(false);
    setDocument(null);
    setError("");
    setProgress(0);

    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setStatus("error");
      setError("Choose a PDF file.");
      return;
    }
    if (file.size > MAX_FILE_SIZE) {
      setStatus("error");
      setError("This file is larger than 10 MB.");
      return;
    }
    if (file.size === 0) {
      setStatus("error");
      setError("This file is empty. Choose a PDF with content.");
      return;
    }

    setStatus("uploading");
    try {
      const result = await uploadPdf(endpoint, file, setProgress);
      setDocument(result);
      setProgress(100);
      setStatus("success");
      onReadyChange?.(true);
    } catch (uploadError) {
      setStatus("error");
      setError(uploadError.message);
    }
  }

  return (
    <section className="upload-card" aria-labelledby={`${endpoint}-heading`}>
      <div className="card-heading">
        <div className="file-icon" aria-hidden="true">
          PDF
        </div>
        <div>
          <h2 id={`${endpoint}-heading`}>{title}</h2>
          <p>{description}</p>
        </div>
        <span className={required ? "tag required-tag" : "tag"}>
          {required ? "Required" : "Optional"}
        </span>
      </div>

      <label className="drop-area">
        <input
          type="file"
          accept=".pdf,application/pdf"
          aria-label={`Choose ${title.toLowerCase()} PDF`}
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = "";
            handleFile(file);
          }}
        />
        <span className="upload-symbol" aria-hidden="true">
          ↑
        </span>
        <span className="drop-title">Choose a PDF to upload</span>
        <span className="drop-help">PDF only · Up to 10 MB</span>
      </label>

      {status === "uploading" && (
        <div className="status-block" role="status" aria-live="polite">
          <div className="status-line">
            <span>Uploading and extracting text…</span>
            <span>{progress}%</span>
          </div>
          <progress value={progress} max="100" aria-label="Upload progress" />
        </div>
      )}

      {status === "success" && (
        <div className="file-result success-result" role="status">
          <span className="result-mark" aria-hidden="true">
            ✓
          </span>
          <span className="result-copy">
            <strong>{document.filename}</strong>
            <span>
              Text extracted · {document.page_count}{" "}
              {document.page_count === 1 ? "page" : "pages"}
            </span>
          </span>
          <span className="success-label">Ready</span>
        </div>
      )}

      {status === "error" && (
        <p className="error-message" role="alert">
          {error}
        </p>
      )}

      {document && (
        <details className="text-preview">
          <summary>
            <span>Preview extracted text</span>
            <span>{document.character_count.toLocaleString()} characters</span>
          </summary>
          <pre>{document.text}</pre>
        </details>
      )}
    </section>
  );
}

export default function App() {
  const [applicationReady, setApplicationReady] = useState(false);

  return (
    <main className="page-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="FormBridge home">
          <span className="brand-mark" aria-hidden="true">
            F
          </span>
          <span>FormBridge</span>
        </a>
        <span className="step-indicator">
          <span className="step-dot" aria-hidden="true" />
          Step 1 of 3
        </span>
      </header>

      <div className="content">
        <div className="intro">
          <p className="eyebrow">LET’S GET STARTED</p>
          <h1>First, let’s look at your documents.</h1>
          <p className="intro-copy">
            Upload the application you need help with. If you have instructions
            for it, add those too. We’ll extract the text so it’s easier to work
            with.
          </p>
        </div>

        <div className="privacy-note">
          <span aria-hidden="true">🔒</span>
          <p>
            Your documents are used for this session and stored temporarily.
            They are removed when the backend stops.
          </p>
        </div>

        <div className="upload-list">
          <DocumentUploader
            title="Application form"
            description="The application you want help completing."
            endpoint="/api/documents/upload"
            required
            onReadyChange={setApplicationReady}
          />
          <DocumentUploader
            title="Application instructions"
            description="Any guide or instructions that came with the form."
            endpoint="/api/documents/instructions"
          />
        </div>

        <div className="continue-row">
          <p>Only PDF files are supported (maximum size 10 MB).</p>
          <button
            className="continue-button"
            type="button"
            disabled={!applicationReady}
          >
            Continue <span aria-hidden="true">→</span>
          </button>
        </div>
      </div>
    </main>
  );
}
