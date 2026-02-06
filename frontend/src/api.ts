/**
 * API service for communicating with the backend.
 *
 * This module handles all HTTP requests to the backend API.
 * The frontend NEVER processes files directly - all processing
 * happens on the backend.
 */

import axios, { AxiosProgressEvent } from "axios";

// Base URL for API requests
// In development, Vite proxy handles /api -> localhost:8000
// In production, configure this appropriately
const API_BASE_URL = import.meta.env.DEV ? "http://localhost:8000" : "/api";

/**
 * Response type for mapping versions endpoint
 */
export interface MappingVersionsResponse {
  versions: string[];
}

/**
 * Validation error detail from backend
 */
export interface ValidationErrorDetail {
  row: number;
  field: string;
  message: string;
  severity: "error" | "warning";
}

/**
 * Error response from generation endpoint
 */
export interface GenerationErrorResponse {
  error: string;
  errors?: ValidationErrorDetail[];
  warnings?: ValidationErrorDetail[];
}

/**
 * Progress callback type for upload progress tracking
 */
export type ProgressCallback = (progress: number) => void;

/**
 * Fetch available mapping versions from the backend.
 *
 * @returns Promise resolving to list of version strings
 */
export async function fetchMappingVersions(): Promise<string[]> {
  try {
    const response = await axios.get<MappingVersionsResponse>(
      `${API_BASE_URL}/mapping-versions`,
    );
    return response.data.versions;
  } catch (error) {
    console.error("Failed to fetch mapping versions:", error);
    // Return default version if backend is unavailable
    return ["v1"];
  }
}

/**
 * Generate marksheets by uploading Excel and PDF to backend.
 *
 * This function:
 * 1. Uploads both files to the backend
 * 2. Tracks upload progress
 * 3. Downloads the resulting ZIP file
 * 4. Triggers browser download
 *
 * @param excelFile - The Excel file containing student data
 * @param pdfTemplate - The PDF template file
 * @param mappingVersion - Which mapping version to use
 * @param onProgress - Callback for progress updates (0-100)
 * @returns Promise resolving when download is complete
 * @throws Error with details if generation fails
 */
export async function generateMarksheets(
  excelFile: File,
  pdfTemplate: File,
  mappingVersion: string,
  onProgress?: ProgressCallback,
): Promise<{ warnings: ValidationErrorDetail[] }> {
  // Build form data for multipart upload
  const formData = new FormData();
  formData.append("excel_file", excelFile);
  formData.append("pdf_template", pdfTemplate);
  formData.append("mapping_version", mappingVersion);

  try {
    // Make the request with progress tracking
    const response = await axios.post(
      `${API_BASE_URL}/generate-marksheets`,
      formData,
      {
        responseType: "blob", // Important: expect binary response
        headers: {
          "Content-Type": "multipart/form-data",
        },
        onUploadProgress: (progressEvent: AxiosProgressEvent) => {
          if (onProgress && progressEvent.total) {
            // Upload is 50% of the total progress
            const uploadProgress = Math.round(
              (progressEvent.loaded / progressEvent.total) * 50,
            );
            onProgress(uploadProgress);
          }
        },
        onDownloadProgress: (progressEvent: AxiosProgressEvent) => {
          if (onProgress && progressEvent.total) {
            // Download is the other 50%
            const downloadProgress =
              50 +
              Math.round((progressEvent.loaded / progressEvent.total) * 50);
            onProgress(downloadProgress);
          }
        },
      },
    );

    // Check for warnings in response headers (could be used for UI display)
    const warnings: ValidationErrorDetail[] = [];

    // Trigger browser download
    const blob = new Blob([response.data], { type: "application/zip" });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "marksheets.zip";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);

    // Complete progress
    if (onProgress) {
      onProgress(100);
    }

    return { warnings };
  } catch (err: unknown) {
    // Type guard for axios errors - axios.isAxiosError properly narrows the type
    if (axios.isAxiosError(err) && err.response) {
      const response = err.response;
      const status = response.status;

      // Handle validation errors (422)
      if (status === 422) {
        // Try to parse error response
        let errorData: GenerationErrorResponse;

        if (response.data instanceof Blob) {
          // Response might be blob, need to parse
          const text = await response.data.text();
          try {
            errorData = JSON.parse(text);
          } catch {
            throw new Error("Validation failed: Unable to parse error details");
          }
        } else {
          errorData = response.data as GenerationErrorResponse;
        }

        // Build detailed error message
        const errorMessages =
          errorData.errors
            ?.map((e) => `Row ${e.row}: ${e.message}`)
            .join("\n") || "Validation failed";

        const validationError = new Error(errorMessages) as Error & {
          validationErrors?: ValidationErrorDetail[];
          validationWarnings?: ValidationErrorDetail[];
        };
        validationError.validationErrors = errorData.errors;
        validationError.validationWarnings = errorData.warnings;
        throw validationError;
      }

      // Handle other errors
      let errorMessage = "Generation failed";
      if (response.data instanceof Blob) {
        const text = await response.data.text();
        try {
          const parsed = JSON.parse(text);
          errorMessage = parsed.detail || errorMessage;
        } catch {
          errorMessage = text || errorMessage;
        }
      } else if (typeof response.data === "object" && response.data !== null) {
        const data = response.data as { detail?: string };
        errorMessage = data.detail || errorMessage;
      }

      throw new Error(errorMessage);
    }

    throw new Error("Failed to connect to server. Is the backend running?");
  }
}

/**
 * Extract PDF field names from a template (debugging utility).
 *
 * @param pdfFile - The PDF template file
 * @returns Promise resolving to list of field names
 */
export async function extractPDFFields(pdfFile: File): Promise<string[]> {
  const formData = new FormData();
  formData.append("pdf_template", pdfFile);

  const response = await axios.post<{ fields: string[] }>(
    `${API_BASE_URL}/pdf-fields`,
    formData,
    {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    },
  );

  return response.data.fields;
}
