# Mapping Configuration Guide

This folder contains JSON mapping files that define how Excel columns map to PDF form fields.

## Purpose

**All Excel column names and PDF field names are defined ONLY in these mapping files.**
Business logic in the application reads these mappings at runtime.

## How to Add a New Mapping Version

1. Copy an existing mapping file (e.g., `mapping_v1.json`) to a new file (e.g., `mapping_v2.json`)
2. Update the `"version"` field
3. Modify the mappings as needed
4. The backend will automatically detect available mapping versions

## Mapping File Structure

```json
{
  "version": "v1",
  "description": "Human-readable description of this mapping version",

  "excel_config": {
    "sheet_name": "Name of the Excel sheet to read",
    "header_row": 4, // 1-based row number containing column headers
    "data_start_row": 5, // 1-based row number where student data begins
    "metadata": {
      "examination_name": { "cell": "B1" }, // Cell containing exam name
      "max_marks": { "cell": "B2" } // Cell containing max marks
    }
  },

  "excel_to_pdf": {
    "Excel_Column_Name": "pdf_field_name"
    // Maps each Excel column header to corresponding PDF form field
  },

  "remarks": {
    "Excel_Remark_Column": "pdf_checkbox_field"
    // Maps remark columns (with TRUE/FALSE) to PDF checkboxes
  },

  "metadata_to_pdf": {
    "examination_name": "pdf_exam_name_field",
    "max_marks": "pdf_max_marks_field"
  },

  "validation": {
    "unique_field": "Excel column that must be unique (e.g., Gr_No)",
    "numeric_fields": [
      "List",
      "of",
      "columns",
      "that",
      "must",
      "be",
      "numbers"
    ],
    "percentage_field": "Excel column containing percentage",
    "total_field": "Excel column containing total marks",
    "max_marks_metadata": "metadata key for max marks"
  }
}
```

## Examples

### Adding a new subject

If you add a "Computer" subject to the Excel sheet:

1. Add the column `Computer` to your Excel
2. Add the field `computer` to your PDF template
3. Update the mapping:
   ```json
   "excel_to_pdf": {
     ...existing mappings...
     "Computer": "computer"
   }
   ```
4. If marks validation is needed, add to `numeric_fields`:
   ```json
   "numeric_fields": [..., "Computer"]
   ```

### Changing a field name

If the PDF field name changes from `student_name` to `pupil_name`:

1. Update only the mapping value:
   ```json
   "excel_to_pdf": {
     "Student_Name": "pupil_name"
   }
   ```

No code changes required!
