"""
FastAPI main application for marksheet generator.

This is the entry point for the backend API.
All business logic is delegated to specialized modules.

Endpoints:
- POST /generate-marksheets: Generate marksheet PDFs from Excel + PDF template
- GET /mapping-versions: List available mapping versions
- POST /pdf-fields: Extract field names from a PDF template (debugging utility)
"""

import tempfile
import zipfile
from pathlib import Path
from io import BytesIO
from typing import Optional, List

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.excel_parser import ExcelParser, ExcelParseError
from app.pdf_generator import PDFGenerator, PDFGenerationError
from app.validator import DataValidator, ValidationResult
from app.utils.mapping_loader import load_mapping, get_available_versions


# =============================================================================
# Application Setup
# =============================================================================

app = FastAPI(
    title="Marksheet Generator API",
    description="Generate student marksheet PDFs from Excel data and PDF templates",
    version="1.0.0"
)

# Enable CORS for local frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Response Models
# =============================================================================

class MappingVersionsResponse(BaseModel):
    """Response model for available mapping versions."""
    versions: List[str]


class ValidationErrorDetail(BaseModel):
    """Detail of a single validation error or warning."""
    row: int
    field: str
    message: str
    severity: str


class GenerationErrorResponse(BaseModel):
    """Error response for generation failures."""
    error: str
    details: Optional[List[ValidationErrorDetail]] = None


class PDFFieldsResponse(BaseModel):
    """Response model for PDF field extraction."""
    fields: List[str]


# =============================================================================
# Endpoints
# =============================================================================

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "marksheet-generator"}


@app.get("/mapping-versions", response_model=MappingVersionsResponse)
async def get_mapping_versions():
    """
    Get list of available mapping versions.
    
    Returns:
        List of version strings (e.g., ["v1", "v2"])
    """
    versions = get_available_versions()
    return MappingVersionsResponse(versions=versions)


@app.post("/pdf-fields", response_model=PDFFieldsResponse)
async def extract_pdf_fields(pdf_template: UploadFile = File(...)):
    """
    Extract form field names from a PDF template.
    
    This is a utility endpoint for debugging and creating mapping configurations.
    It helps identify what field names exist in a PDF template.
    
    Args:
        pdf_template: The PDF template file
        
    Returns:
        List of field names found in the PDF
    """
    try:
        pdf_bytes = await pdf_template.read()
        fields = PDFGenerator.get_pdf_field_names(pdf_bytes)
        return PDFFieldsResponse(fields=fields)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read PDF: {str(e)}")


@app.post("/generate-marksheets")
async def generate_marksheets(
    excel_file: UploadFile = File(..., description="Excel file with student data"),
    pdf_template: UploadFile = File(..., description="PDF template with form fields"),
    mapping_version: str = Form(default="v1", description="Mapping version to use")
):
    """
    Generate marksheet PDFs from Excel data and a PDF template.
    
    Processing Flow:
    1. Load the specified mapping configuration
    2. Parse Excel file and extract student data
    3. Validate the data
    4. Generate individual PDFs for each student
    5. Bundle all PDFs into a ZIP file
    6. Return the ZIP file
    
    Args:
        excel_file: Excel file containing student data (must match mapping schema)
        pdf_template: Fillable PDF template (field names must match mapping)
        mapping_version: Which mapping version to use (default: "v1")
        
    Returns:
        ZIP file containing individual marksheet PDFs
        
    Raises:
        HTTPException: If any step fails with detailed error messages
    """
    
    # -------------------------------------------------------------------------
    # Step 1: Load Mapping Configuration
    # -------------------------------------------------------------------------
    try:
        mapping = load_mapping(mapping_version)
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=500, detail=f"Invalid mapping file: {str(e)}")
    
    # -------------------------------------------------------------------------
    # Step 2: Read Uploaded Files
    # -------------------------------------------------------------------------
    try:
        excel_bytes = await excel_file.read()
        pdf_bytes = await pdf_template.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read uploaded files: {str(e)}")
    
    # -------------------------------------------------------------------------
    # Step 3: Parse Excel File
    # -------------------------------------------------------------------------
    parser = ExcelParser(mapping)
    try:
        parsed_data = parser.parse(excel_bytes)
    except ExcelParseError as e:
        raise HTTPException(status_code=400, detail=f"Excel parsing error: {str(e)}")
    
    students = parsed_data["students"]
    metadata = parsed_data["metadata"]
    
    if not students:
        raise HTTPException(status_code=400, detail="No student data found in Excel file")
    
    # -------------------------------------------------------------------------
    # Step 4: Validate Data
    # -------------------------------------------------------------------------
    validator = DataValidator(mapping)
    validation_result = validator.validate(students, metadata)
    
    if not validation_result.is_valid:
        # Return detailed validation errors
        error_details = [
            ValidationErrorDetail(
                row=err.row,
                field=err.field,
                message=err.message,
                severity=err.severity
            )
            for err in validation_result.errors
        ]
        raise HTTPException(
            status_code=422,
            detail={
                "error": "Validation failed",
                "errors": [detail.model_dump() for detail in error_details],
                "warnings": [
                    {
                        "row": w.row,
                        "field": w.field,
                        "message": w.message,
                        "severity": w.severity
                    }
                    for w in validation_result.warnings
                ]
            }
        )
    
    # -------------------------------------------------------------------------
    # Step 5: Generate PDFs
    # -------------------------------------------------------------------------
    generator = PDFGenerator(mapping)
    generated_pdfs: List[tuple] = []  # List of (filename, pdf_bytes)
    
    # Get the unique field name from mapping for filename generation
    unique_field = mapping["validation"].get("unique_field", "Gr_No")
    
    for idx, student in enumerate(students):
        try:
            pdf_data = generator.generate_pdf(pdf_bytes, student, metadata)
            
            # Generate filename using the unique identifier
            identifier = student.get(unique_field, f"student_{idx + 1}")
            filename = f"marksheet_{identifier}.pdf"
            
            generated_pdfs.append((filename, pdf_data))
            
        except PDFGenerationError as e:
            row_num = student.get("_excel_row", idx + 1)
            raise HTTPException(
                status_code=500,
                detail=f"PDF generation failed for row {row_num}: {str(e)}"
            )
    
    # -------------------------------------------------------------------------
    # Step 6: Create ZIP File
    # -------------------------------------------------------------------------
    zip_buffer = BytesIO()
    
    try:
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for filename, pdf_data in generated_pdfs:
                zip_file.writestr(filename, pdf_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create ZIP file: {str(e)}")
    
    # Prepare response
    zip_buffer.seek(0)
    
    # Include warnings in response headers if any
    headers = {}
    if validation_result.warnings:
        warning_count = len(validation_result.warnings)
        headers["X-Validation-Warnings"] = str(warning_count)
    
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": "attachment; filename=marksheets.zip",
            **headers
        }
    )


# =============================================================================
# Error Handlers
# =============================================================================

@app.exception_handler(Exception)
async def generic_exception_handler(request, exc):
    """Handle unexpected errors with a generic message."""
    return HTTPException(
        status_code=500,
        detail=f"An unexpected error occurred: {str(exc)}"
    )


# =============================================================================
# Application Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
