/**
 * Main App component for Marksheet Generator.
 *
 * This is the main UI container that orchestrates:
 * 1. File uploads (Excel + PDF)
 * 2. Mapping version selection
 * 3. Generation trigger
 * 4. Progress display
 * 5. Result/error display
 *
 * IMPORTANT: This component does NOT process any files.
 * All file processing happens on the backend.
 */

import { useState, useEffect, useCallback } from "react";
import {
  FileDropzone,
  MappingSelector,
  ProgressIndicator,
  StatusMessage,
} from "./components";
import {
  fetchMappingVersions,
  generateMarksheets,
  ValidationErrorDetail,
} from "./api";

// Accepted file types for dropzones
const EXCEL_ACCEPT = {
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [
    ".xlsx",
  ],
  "application/vnd.ms-excel": [".xls"],
};

const PDF_ACCEPT = {
  "application/pdf": [".pdf"],
};

// Application state type
type AppStatus = "idle" | "loading" | "generating" | "success" | "error";

function App() {
  // File states
  const [excelFile, setExcelFile] = useState<File | null>(null);
  const [pdfTemplate, setPdfTemplate] = useState<File | null>(null);

  // Mapping version states
  const [mappingVersions, setMappingVersions] = useState<string[]>(["v1"]);
  const [selectedVersion, setSelectedVersion] = useState<string>("v1");
  const [versionsLoading, setVersionsLoading] = useState(true);

  // Generation states
  const [status, setStatus] = useState<AppStatus>("idle");
  const [progress, setProgress] = useState(0);
  const [progressMessage, setProgressMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [errorDetails, setErrorDetails] = useState<ValidationErrorDetail[]>([]);
  const [warningDetails, setWarningDetails] = useState<ValidationErrorDetail[]>(
    [],
  );

  // Fetch available mapping versions on mount
  useEffect(() => {
    const loadVersions = async () => {
      setVersionsLoading(true);
      try {
        const versions = await fetchMappingVersions();
        if (versions.length > 0) {
          setMappingVersions(versions);
          setSelectedVersion(versions[0]);
        }
      } catch (error) {
        console.error("Failed to load mapping versions:", error);
      } finally {
        setVersionsLoading(false);
      }
    };

    loadVersions();
  }, []);

  // Check if we can generate (both files selected)
  const canGenerate =
    excelFile !== null && pdfTemplate !== null && status !== "generating";

  // Handle progress updates
  const handleProgress = useCallback((prog: number) => {
    setProgress(prog);
    if (prog < 50) {
      setProgressMessage("Uploading files...");
    } else if (prog < 100) {
      setProgressMessage("Generating marksheets...");
    } else {
      setProgressMessage("Download complete!");
    }
  }, []);

  // Handle generate button click
  const handleGenerate = async () => {
    if (!excelFile || !pdfTemplate) return;

    // Reset states
    setStatus("generating");
    setProgress(0);
    setProgressMessage("Starting...");
    setErrorMessage("");
    setErrorDetails([]);
    setWarningDetails([]);

    try {
      const result = await generateMarksheets(
        excelFile,
        pdfTemplate,
        selectedVersion,
        handleProgress,
      );

      setStatus("success");
      setWarningDetails(result.warnings);
    } catch (error) {
      setStatus("error");

      if (error instanceof Error) {
        setErrorMessage(error.message);

        // Check for validation errors attached to the error
        const errorWithDetails = error as Error & {
          validationErrors?: ValidationErrorDetail[];
          validationWarnings?: ValidationErrorDetail[];
        };

        if (errorWithDetails.validationErrors) {
          setErrorDetails(errorWithDetails.validationErrors);
        }
        if (errorWithDetails.validationWarnings) {
          setWarningDetails(errorWithDetails.validationWarnings);
        }
      } else {
        setErrorMessage("An unknown error occurred");
      }
    }
  };

  // Handle reset
  const handleReset = () => {
    setExcelFile(null);
    setPdfTemplate(null);
    setStatus("idle");
    setProgress(0);
    setProgressMessage("");
    setErrorMessage("");
    setErrorDetails([]);
    setWarningDetails([]);
  };

  return (
    <>
      <div className="container">
        {/* Header */}
        <header className="header">
          <h1>📄 Marksheet Generator</h1>
          <p>Generate student marksheet PDFs from Excel data</p>
        </header>

        {/* Step 1: Upload Excel */}
        <div className="card">
          <h2>
            <span className="step-number">1</span>
            Upload Excel File
          </h2>
          <FileDropzone
            file={excelFile}
            onFileSelect={setExcelFile}
            accept={EXCEL_ACCEPT}
            label="Drop Excel file here or click to browse"
            description="Supports .xlsx and .xls files"
          />
        </div>

        {/* Step 2: Upload PDF Template */}
        <div className="card">
          <h2>
            <span className="step-number">2</span>
            Upload PDF Template
          </h2>
          <FileDropzone
            file={pdfTemplate}
            onFileSelect={setPdfTemplate}
            accept={PDF_ACCEPT}
            label="Drop PDF template here or click to browse"
            description="Must be a fillable PDF form"
          />
        </div>

        {/* Step 3: Select Mapping & Generate */}
        <div className="card">
          <h2>
            <span className="step-number">3</span>
            Generate Marksheets
          </h2>

          <MappingSelector
            selectedVersion={selectedVersion}
            versions={mappingVersions}
            isLoading={versionsLoading}
            onVersionChange={setSelectedVersion}
          />

          <div style={{ marginTop: "1.5rem" }}>
            <button
              className="btn btn-primary"
              onClick={handleGenerate}
              disabled={!canGenerate}
            >
              {status === "generating" ? (
                <>
                  <span className="spinner" />
                  Generating...
                </>
              ) : (
                "🚀 Generate Marksheets"
              )}
            </button>
          </div>

          {/* Progress indicator */}
          {status === "generating" && (
            <ProgressIndicator progress={progress} message={progressMessage} />
          )}

          {/* Success message */}
          {status === "success" && (
            <>
              <StatusMessage
                type="success"
                message="Marksheets generated successfully! Check your downloads folder."
              />
              {warningDetails.length > 0 && (
                <StatusMessage
                  type="warning"
                  message="Generation completed with warnings:"
                  details={warningDetails}
                />
              )}
              <button
                className="btn btn-secondary"
                onClick={handleReset}
                style={{ marginTop: "1rem" }}
              >
                Generate Another Batch
              </button>
            </>
          )}

          {/* Error message */}
          {status === "error" && (
            <>
              <StatusMessage
                type="error"
                message={errorMessage}
                details={errorDetails}
              />
              {warningDetails.length > 0 && (
                <StatusMessage
                  type="warning"
                  message="Additional warnings:"
                  details={warningDetails}
                />
              )}
              <button
                className="btn btn-secondary"
                onClick={handleReset}
                style={{ marginTop: "1rem" }}
              >
                Try Again
              </button>
            </>
          )}
        </div>
      </div>

      {/* Footer */}
      <footer className="footer">
        <p>Marksheet Generator • Local-only • No data leaves your computer</p>
      </footer>
    </>
  );
}

export default App;
