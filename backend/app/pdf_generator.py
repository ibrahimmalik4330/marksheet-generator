"""
PDF generation module for marksheet generator.

This module handles filling PDF templates with student data.
All field name access is driven by the mapping configuration.
NO HARDCODED FIELD NAMES are used in this module.

Uses PyMuPDF (fitz) for reliable form field filling.
"""

from typing import Dict, Any, List
from io import BytesIO

import fitz  # PyMuPDF


class PDFGenerationError(Exception):
    """Raised when PDF generation fails."""
    pass


class PDFGenerator:
    """
    Mapping-driven PDF generator.
    
    All field access is determined by the mapping configuration.
    This class does NOT know about specific field names like "student_name" -
    it only knows about keys from the mapping config.
    """
    
    def __init__(self, mapping: Dict[str, Any]):
        """
        Initialize generator with a mapping configuration.
        
        Args:
            mapping: The loaded mapping configuration dictionary
        """
        self.mapping = mapping
        self.excel_to_pdf = mapping["excel_to_pdf"]
        self.remarks = mapping.get("remarks", {})
        self.metadata_to_pdf = mapping.get("metadata_to_pdf", {})
    
    def generate_pdf(
        self, 
        template_bytes: bytes, 
        student_data: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> bytes:
        """
        Generate a filled PDF for one student.
        
        Args:
            template_bytes: Raw bytes of the PDF template
            student_data: Dictionary of student data (using Excel column names as keys)
            metadata: Metadata dictionary (e.g., exam name, max marks)
            
        Returns:
            Bytes of the filled PDF
            
        Raises:
            PDFGenerationError: If PDF generation fails
        """
        try:
            # Open PDF from bytes using PyMuPDF
            pdf = fitz.open(stream=template_bytes, filetype="pdf")
            
            # Check if PDF has form fields
            has_fields = False
            for page in pdf:
                if page.widgets():
                    has_fields = True
                    break
            
            if not has_fields:
                pdf.close()
                raise PDFGenerationError(
                    "PDF template does not appear to have fillable form fields. "
                    "Please use a PDF with named form fields."
                )
            
            # Build the field values dictionary using mapping
            field_values = self._build_field_values(student_data, metadata)
            
            # Fill form fields using PyMuPDF
            self._fill_form_fields_fitz(pdf, field_values, student_data)
            
            # Write to bytes
            output_bytes = pdf.tobytes()
            pdf.close()
            
            return output_bytes
            
        except PDFGenerationError:
            raise
        except Exception as e:
            raise PDFGenerationError(f"Failed to generate PDF: {str(e)}")
    
    def _build_field_values(
        self, 
        student_data: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Build a dictionary mapping PDF field names to values.
        
        Uses the mapping configuration to translate Excel column names
        to PDF field names.
        """
        field_values = {}
        
        # Get percentage value for formatting and grade calculation
        percentage_excel_col = self.mapping.get("validation", {}).get("percentage_field", "percentage")
        percentage_pdf_field = self.excel_to_pdf.get(percentage_excel_col, "percentage")
        raw_percentage = student_data.get(percentage_excel_col)
        
        # Calculate formatted percentage and grade
        formatted_percentage = None
        calculated_grade = None
        if raw_percentage is not None:
            # Convert decimal to percentage if needed (0.8525 -> 85.25)
            pct_value = float(raw_percentage)
            if pct_value < 1:
                pct_value = pct_value * 100
            
            # Calculate grade based on grading criteria from metadata
            grading_str = metadata.get("grading", "")
            calculated_grade = self._calculate_grade(pct_value, grading_str)
            
            # Format percentage with grade (e.g., "85.25% A")
            if calculated_grade:
                formatted_percentage = f"{pct_value:.2f}% {calculated_grade}"
            else:
                formatted_percentage = f"{pct_value:.2f}%"
        
        # Map regular fields (Excel column -> PDF field)
        for excel_col, pdf_field in self.excel_to_pdf.items():
            value = student_data.get(excel_col)
            if value is not None:
                # Special handling for percentage field
                if excel_col == percentage_excel_col and formatted_percentage:
                    field_values[pdf_field] = formatted_percentage
                else:
                    field_values[pdf_field] = str(value)
        
        # Map metadata fields
        for meta_key, pdf_field in self.metadata_to_pdf.items():
            value = metadata.get(meta_key)
            if value is not None:
                field_values[pdf_field] = str(value)
        
        return field_values
    
    def _calculate_grade(self, percentage: float, grading_str: str) -> str:
        """
        Calculate grade based on percentage and grading criteria string.
        
        Grading string format: "F: <33%, E: ≥33% & <40%, D: ≥40% & <60%, ..."
        
        Args:
            percentage: The percentage value (e.g., 85.25)
            grading_str: The grading criteria string from Excel
            
        Returns:
            The calculated grade (e.g., "A", "B", "C")
        """
        if not grading_str:
            return ""
        
        # Parse the grading string
        # Format: "F: <33%, E: ≥33% & <40%, D: ≥40% & <60%, C: ≥60% & <70%, B: ≥70% & <80%, A: ≥80% & <90%, A+: ≥90%"
        grades = []
        
        for part in grading_str.split(","):
            part = part.strip()
            if ":" not in part:
                continue
            
            grade_name, criteria = part.split(":", 1)
            grade_name = grade_name.strip()
            criteria = criteria.strip()
            
            # Parse criteria
            min_val = 0
            max_val = 100
            
            # Handle different formats
            if "&" in criteria:
                # Format: ≥33% & <40%
                parts = criteria.split("&")
                for p in parts:
                    p = p.strip().replace("%", "")
                    if p.startswith("≥") or p.startswith(">="):
                        min_val = float(p.replace("≥", "").replace(">=", "").strip())
                    elif p.startswith("<"):
                        max_val = float(p.replace("<", "").strip())
            elif criteria.startswith("<"):
                # Format: <33%
                max_val = float(criteria.replace("<", "").replace("%", "").strip())
                min_val = 0
            elif "≥" in criteria or ">=" in criteria:
                # Format: ≥90%
                min_val = float(criteria.replace("≥", "").replace(">=", "").replace("%", "").strip())
                max_val = 101  # No upper limit
            
            grades.append((grade_name, min_val, max_val))
        
        # Find matching grade
        for grade_name, min_val, max_val in grades:
            if min_val <= percentage < max_val:
                return grade_name
        
        # Fallback: if percentage >= 90 and no match, return highest grade
        if percentage >= 90:
            return "A+"
        
        return ""
    
    def _fill_form_fields_fitz(
        self, 
        pdf: fitz.Document, 
        field_values: Dict[str, str],
        student_data: Dict[str, Any]
    ):
        """
        Fill form fields in the PDF using PyMuPDF.
        
        Handles both text fields and checkboxes.
        """
        # Text styling configuration (can be customized)
        # Font size: None means use field's default
        # Text color: RGB tuple (0-1 range), e.g., (0, 0, 0) for black
        text_fontsize = self.mapping.get("pdf_style", {}).get("font_size", None)
        text_color = self.mapping.get("pdf_style", {}).get("text_color", None)
        
        # Iterate through all pages
        for page in pdf:
            # Get all widgets (form fields) on the page
            for widget in page.widgets():
                field_name = widget.field_name
                
                if not field_name:
                    continue
                
                # Handle text fields
                if widget.field_type == fitz.PDF_WIDGET_TYPE_TEXT:
                    if field_name in field_values:
                        widget.field_value = field_values[field_name]
                        
                        # Apply text styling if configured
                        if text_fontsize is not None:
                            widget.text_fontsize = text_fontsize
                        if text_color is not None:
                            widget.text_color = text_color
                        
                        widget.update()
                
                # Handle checkboxes (for remarks if any)
                elif widget.field_type == fitz.PDF_WIDGET_TYPE_CHECKBOX:
                    # Check if this is a remark checkbox
                    for excel_col, pdf_field in self.remarks.items():
                        if field_name == pdf_field:
                            value = student_data.get(excel_col)
                            is_checked = self._is_truthy(value)
                            widget.field_value = is_checked
                            widget.update()
                            break

    @staticmethod
    def _is_truthy(value: Any) -> bool:
        """Check if a value represents TRUE (for checkbox fields)."""
        if value is None:
            return False
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return value == 1
        str_value = str(value).strip().lower()
        return str_value in ("true", "yes", "1", "x")
    
    def get_expected_pdf_fields(self) -> List[str]:
        """
        Get the list of PDF field names expected by the current mapping.
        
        Returns:
            List of expected PDF field names
        """
        fields = list(self.excel_to_pdf.values())
        fields.extend(self.remarks.values())
        fields.extend(self.metadata_to_pdf.values())
        return fields
    
    @staticmethod
    def get_pdf_field_names(template_bytes: bytes) -> List[str]:
        """
        Extract all form field names from a PDF template.
        
        Useful for debugging and creating mapping configurations.
        
        Args:
            template_bytes: Raw bytes of the PDF template
            
        Returns:
            List of field names found in the PDF
        """
        try:
            pdf = fitz.open(stream=template_bytes, filetype="pdf")
            field_names = []
            
            for page in pdf:
                for widget in page.widgets():
                    name = widget.field_name
                    if name and name not in field_names:
                        field_names.append(name)
            
            pdf.close()
            return field_names
        except Exception:
            return []
