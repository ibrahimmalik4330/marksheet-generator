"""
Validator module for marksheet data.

This module handles all validation of student data.
All field name access is driven by the mapping configuration.
NO HARDCODED FIELD NAMES are used in this module.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field


@dataclass
class ValidationError:
    """Represents a single validation error."""
    row: int  # Excel row number
    field: str  # Field name that caused the error
    message: str  # Human-readable error message
    severity: str = "error"  # "error" or "warning"


@dataclass
class ValidationResult:
    """Result of validation containing errors and warnings."""
    is_valid: bool
    errors: List[ValidationError] = field(default_factory=list)
    warnings: List[ValidationError] = field(default_factory=list)
    
    def add_error(self, row: int, field: str, message: str):
        """Add a validation error."""
        self.errors.append(ValidationError(row, field, message, "error"))
        self.is_valid = False
    
    def add_warning(self, row: int, field: str, message: str):
        """Add a validation warning (does not fail validation)."""
        self.warnings.append(ValidationError(row, field, message, "warning"))


class DataValidator:
    """
    Schema-driven data validator.
    
    All validation rules are determined by the mapping configuration.
    This class does NOT know about specific field names like "Gr_No" -
    it only knows about validation rules from the mapping config.
    """
    
    def __init__(self, mapping: Dict[str, Any]):
        """
        Initialize validator with a mapping configuration.
        
        Args:
            mapping: The loaded mapping configuration dictionary
        """
        self.mapping = mapping
        self.validation_config = mapping["validation"]
        self.remarks = mapping["remarks"]
    
    def validate(
        self, 
        students: List[Dict[str, Any]], 
        metadata: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validate all student data.
        
        Args:
            students: List of student data dictionaries
            metadata: Metadata extracted from Excel
            
        Returns:
            ValidationResult containing any errors and warnings
        """
        result = ValidationResult(is_valid=True)
        
        # Run all validations
        self._validate_unique_field(students, result)
        self._validate_numeric_fields(students, result)
        # Only validate remarks if remarks are configured
        if self.remarks:
            self._validate_single_remark(students, result)
        self._validate_percentage(students, metadata, result)
        
        return result
    
    def _validate_unique_field(
        self, 
        students: List[Dict[str, Any]], 
        result: ValidationResult
    ):
        """
        Validate that the unique field (e.g., Gr_No) has no duplicates.
        
        The field name is read from mapping config, not hardcoded.
        """
        unique_field = self.validation_config.get("unique_field")
        if not unique_field:
            return
        
        seen_values: Dict[Any, int] = {}  # value -> first occurrence row
        
        for student in students:
            row_num = student.get("_excel_row", 0)
            value = student.get(unique_field)
            
            if value is None or str(value).strip() == "":
                result.add_error(
                    row=row_num,
                    field=unique_field,
                    message=f"{unique_field} is empty"
                )
                continue
            
            if value in seen_values:
                result.add_error(
                    row=row_num,
                    field=unique_field,
                    message=f"Duplicate {unique_field}: '{value}' (first seen in row {seen_values[value]})"
                )
            else:
                seen_values[value] = row_num
    
    def _validate_numeric_fields(
        self, 
        students: List[Dict[str, Any]], 
        result: ValidationResult
    ):
        """
        Validate that numeric fields contain valid numbers.
        
        The field names are read from mapping config, not hardcoded.
        """
        numeric_fields = self.validation_config.get("numeric_fields", [])
        
        for student in students:
            row_num = student.get("_excel_row", 0)
            
            for field_name in numeric_fields:
                value = student.get(field_name)
                
                # Allow None or empty - just skip (could add "required" validation separately)
                if value is None or str(value).strip() == "":
                    continue
                
                # Check if value is numeric
                if not self._is_numeric(value):
                    result.add_error(
                        row=row_num,
                        field=field_name,
                        message=f"{field_name} must be a number, got: '{value}'"
                    )
    
    def _validate_single_remark(
        self, 
        students: List[Dict[str, Any]], 
        result: ValidationResult
    ):
        """
        Validate that only ONE remark checkbox is selected per student.
        
        Remark field names are read from mapping config, not hardcoded.
        """
        remark_fields = list(self.remarks.keys())
        
        for student in students:
            row_num = student.get("_excel_row", 0)
            
            # Count how many remarks are selected (TRUE/True/true/1)
            selected_remarks = []
            for field_name in remark_fields:
                value = student.get(field_name)
                if self._is_truthy(value):
                    selected_remarks.append(field_name)
            
            if len(selected_remarks) > 1:
                result.add_error(
                    row=row_num,
                    field="remarks",
                    message=f"Multiple remarks selected: {selected_remarks}. Only one is allowed."
                )
            elif len(selected_remarks) == 0:
                # This is a warning, not an error - student might have no remark
                result.add_warning(
                    row=row_num,
                    field="remarks",
                    message="No remark selected for this student"
                )
    
    def _validate_percentage(
        self, 
        students: List[Dict[str, Any]], 
        metadata: Dict[str, Any],
        result: ValidationResult
    ):
        """
        Validate that percentage matches calculated value.
        
        Uses total field and max marks from metadata.
        Raises warnings for mismatches (not errors).
        """
        percentage_field = self.validation_config.get("percentage_field")
        total_field = self.validation_config.get("total_field")
        max_marks_key = self.validation_config.get("max_marks_metadata")
        
        if not all([percentage_field, total_field, max_marks_key]):
            return
        
        max_marks = metadata.get(max_marks_key)
        if not max_marks or not self._is_numeric(max_marks):
            result.add_warning(
                row=0,
                field="metadata",
                message=f"Max marks metadata is invalid: '{max_marks}'. Cannot validate percentages."
            )
            return
        
        max_marks = float(max_marks)
        if max_marks <= 0:
            result.add_warning(
                row=0,
                field="metadata",
                message=f"Max marks must be positive, got: {max_marks}"
            )
            return
        
        for student in students:
            row_num = student.get("_excel_row", 0)
            
            total_value = student.get(total_field)
            percentage_value = student.get(percentage_field)
            
            # Skip if either value is missing
            if not self._is_numeric(total_value) or not self._is_numeric(percentage_value):
                continue
            
            total = float(total_value)
            given_percentage = float(percentage_value)
            
            # If percentage is less than 1, it's likely stored as a decimal (e.g., 0.8525 = 85.25%)
            # Convert to percentage format for comparison
            if given_percentage < 1:
                given_percentage = given_percentage * 100
            
            # Calculate expected percentage
            expected_percentage = (total / max_marks) * 100
            
            # Allow small tolerance for floating point
            tolerance = 0.5
            if abs(expected_percentage - given_percentage) > tolerance:
                result.add_warning(
                    row=row_num,
                    field=percentage_field,
                    message=(
                        f"Percentage mismatch: given {given_percentage}%, "
                        f"expected {expected_percentage:.2f}% "
                        f"(based on {total}/{max_marks})"
                    )
                )
    
    @staticmethod
    def _is_numeric(value: Any) -> bool:
        """Check if a value can be converted to a number."""
        if value is None:
            return False
        if isinstance(value, (int, float)):
            return True
        try:
            float(str(value).strip())
            return True
        except (ValueError, TypeError):
            return False
    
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
