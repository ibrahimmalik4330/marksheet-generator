/**
 * FileDropzone component for file upload.
 *
 * Uses react-dropzone for drag-and-drop functionality.
 * This component only handles UI - NO file processing happens here.
 */

import React, { useCallback } from "react";
import { useDropzone, Accept } from "react-dropzone";

interface FileDropzoneProps {
  /** Currently selected file (if any) */
  file: File | null;
  /** Callback when a file is selected */
  onFileSelect: (file: File | null) => void;
  /** Accepted file types configuration */
  accept: Accept;
  /** Label describing what file to upload */
  label: string;
  /** Description shown in the dropzone */
  description: string;
}

export const FileDropzone: React.FC<FileDropzoneProps> = ({
  file,
  onFileSelect,
  accept,
  label,
  description,
}: FileDropzoneProps) => {
  // Handle file drop
  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        onFileSelect(acceptedFiles[0]);
      }
    },
    [onFileSelect],
  );

  // Configure dropzone
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept,
    multiple: false, // Only accept single file
  });

  // Handle remove button click
  const handleRemove = (e: React.MouseEvent) => {
    e.stopPropagation(); // Prevent dropzone click
    onFileSelect(null);
  };

  // Build class names based on state
  const dropzoneClasses = [
    "dropzone",
    isDragActive && "active",
    file && "has-file",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div {...getRootProps()} className={dropzoneClasses}>
      <input {...getInputProps()} />

      {file ? (
        // File selected state
        <div className="file-info">
          <span>✓ {file.name}</span>
          <button
            type="button"
            className="remove-btn"
            onClick={handleRemove}
            aria-label="Remove file"
          >
            (Remove)
          </button>
        </div>
      ) : (
        // No file state
        <>
          <p>{label}</p>
          <p style={{ fontSize: "0.875rem" }}>{description}</p>
        </>
      )}
    </div>
  );
};

export default FileDropzone;
