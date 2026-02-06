"""
Excel parsing module for marksheet generator.

This module handles all Excel file reading operations.
All column name access is driven by the mapping configuration.
NO HARDCODED COLUMN NAMES are used in this module.
"""

from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet


class ExcelParseError(Exception):
    """Raised when Excel parsing fails."""
    pass


class ExcelParser:
    """
    Schema-driven Excel parser.
    
    All column access is determined by the mapping configuration.
    This class does NOT know about specific column names like "Student_Name" -
    it only knows about keys from the mapping config.
    """
    
    def __init__(self, mapping: Dict[str, Any]):
        """
        Initialize parser with a mapping configuration.
        
        Args:
            mapping: The loaded mapping configuration dictionary
        """
        self.mapping = mapping
        self.excel_config = mapping["excel_config"]
        self.excel_to_pdf = mapping["excel_to_pdf"]
        self.remarks = mapping["remarks"]
        self.validation_config = mapping["validation"]
    
    def parse(self, file_bytes: bytes) -> Dict[str, Any]:
        """
        Parse an Excel file and extract student data.
        
        Args:
            file_bytes: Raw bytes of the Excel file
            
        Returns:
            Dictionary containing:
            - metadata: Dict with exam info
            - headers: List of column headers found
            - students: List of student data dictionaries
            
        Raises:
            ExcelParseError: If parsing fails
        """
        try:
            workbook = load_workbook(filename=BytesIO(file_bytes), data_only=True)
        except Exception as e:
            raise ExcelParseError(f"Failed to open Excel file: {str(e)}")
        
        # Get the sheet by configured name
        sheet_name = self.excel_config["sheet_name"]
        if sheet_name not in workbook.sheetnames:
            raise ExcelParseError(
                f"Sheet '{sheet_name}' not found. "
                f"Available sheets: {workbook.sheetnames}"
            )
        
        sheet = workbook[sheet_name]
        
        # Extract metadata from configured cells
        metadata = self._extract_metadata(sheet)
        
        # Extract headers from configured row
        headers, header_col_map = self._extract_headers(sheet)
        
        # Calculate max_total from column headers that have (max) format
        # e.g., english(100), computer_studies(50) -> sum = 900
        max_total = self._calculate_max_total(headers)
        metadata["max_total"] = max_total
        
        # Validate that all required headers exist
        missing_headers = self._validate_headers(headers)
        if missing_headers:
            raise ExcelParseError(
                f"Missing required columns: {missing_headers}"
            )
        
        # Extract student rows
        students = self._extract_students(sheet, header_col_map)
        
        return {
            "metadata": metadata,
            "headers": headers,
            "students": students
        }
    
    def _extract_metadata(self, sheet: Worksheet) -> Dict[str, Any]:
        """
        Extract metadata values from configured cells.
        
        Args:
            sheet: The openpyxl worksheet
            
        Returns:
            Dictionary of metadata key -> value
        """
        metadata = {}
        metadata_config = self.excel_config.get("metadata", {})
        
        for key, config in metadata_config.items():
            cell_address = config["cell"]
            value = sheet[cell_address].value
            metadata[key] = value
        
        return metadata
    
    def _extract_headers(self, sheet: Worksheet) -> Tuple[List[str], Dict[str, int]]:
        """
        Extract column headers from the configured header row.
        
        Args:
            sheet: The openpyxl worksheet
            
        Returns:
            Tuple of (list of header names, dict mapping header name to column index)
        """
        header_row = self.excel_config["header_row"]
        headers = []
        header_col_map = {}
        
        for col_idx, cell in enumerate(sheet[header_row], start=1):
            if cell.value is not None:
                header_name = str(cell.value).strip()
                headers.append(header_name)
                header_col_map[header_name] = col_idx
        
        return headers, header_col_map
    
    def _validate_headers(self, found_headers: List[str]) -> List[str]:
        """
        Check that all required headers from the mapping exist.
        
        Args:
            found_headers: List of headers found in the Excel file
            
        Returns:
            List of missing header names (empty if all present)
        """
        # Get all required headers from the mapping
        required_headers = set(self.excel_to_pdf.keys())
        required_headers.update(self.remarks.keys())
        
        # Remove optional fields from required set
        optional_fields = set(self.mapping.get("optional_fields", []))
        required_headers = required_headers - optional_fields
        
        found_set = set(found_headers)
        missing = required_headers - found_set
        
        return list(missing)
    
    def _extract_students(
        self, 
        sheet: Worksheet, 
        header_col_map: Dict[str, int]
    ) -> List[Dict[str, Any]]:
        """
        Extract student data rows.
        
        Args:
            sheet: The openpyxl worksheet
            header_col_map: Mapping of header name to column index
            
        Returns:
            List of dictionaries, each containing one student's data
        """
        students = []
        data_start_row = self.excel_config["data_start_row"]
        
        # Determine which headers we need (from mapping)
        all_headers = list(self.excel_to_pdf.keys()) + list(self.remarks.keys())
        
        # Iterate through rows until we hit an empty row
        row_num = data_start_row
        max_row = sheet.max_row
        
        while row_num <= max_row:
            row_data = {}
            is_empty_row = True
            
            for header in all_headers:
                if header in header_col_map:
                    col_idx = header_col_map[header]
                    cell_value = sheet.cell(row=row_num, column=col_idx).value
                    row_data[header] = cell_value
                    
                    if cell_value is not None:
                        is_empty_row = False
                else:
                    # Header not found - will be caught by validation
                    row_data[header] = None
            
            if is_empty_row:
                # Stop at first completely empty row
                break
            
            # Store the Excel row number for error reporting
            row_data["_excel_row"] = row_num
            students.append(row_data)
            row_num += 1
        
        return students
    
    def get_expected_headers(self) -> List[str]:
        """
        Get the list of headers expected by the current mapping.
        
        Returns:
            List of expected Excel column header names
        """
        headers = list(self.excel_to_pdf.keys())
        headers.extend(self.remarks.keys())
        return headers
    
    def _calculate_max_total(self, headers: List[str]) -> int:
        """
        Calculate total max marks by extracting numbers from column headers.
        
        Headers like 'english(100)', 'computer_studies(50)' contain the max marks
        for each subject in parentheses. This method sums all those values.
        
        Args:
            headers: List of column header names
            
        Returns:
            Total max marks (sum of all subject max marks)
        """
        import re
        total = 0
        
        for header in headers:
            # Match pattern like "subject_name(100)" to extract the number
            match = re.search(r'\((\d+)\)$', header)
            if match:
                total += int(match.group(1))
        
        return total
