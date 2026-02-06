# Marksheet Generator Backend

A FastAPI-based backend for generating student marksheet PDFs from Excel data.

## Architecture

This backend follows a **schema-driven, mapping-based** architecture:

- **NO hardcoded field names** in business logic
- All Excel column names and PDF field names are defined in mapping configuration files
- Changing Excel/PDF structure requires ONLY updating the mapping file

## Directory Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI endpoints
│   ├── excel_parser.py      # Schema-driven Excel parsing
│   ├── pdf_generator.py     # Mapping-driven PDF generation
│   ├── validator.py         # Data validation
│   ├── mappings/            # Mapping configuration files
│   │   ├── mapping_v1.json  # Version 1 mapping
│   │   └── README.md        # Mapping documentation
│   └── utils/
│       └── mapping_loader.py # Mapping configuration loader
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Create Virtual Environment

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Server

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API will be available at `http://localhost:8000`

### 4. API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation.

## API Endpoints

### `POST /generate-marksheets`

Generate marksheet PDFs from Excel data.

**Request:**

- `excel_file`: Excel file (multipart form-data)
- `pdf_template`: PDF template (multipart form-data)
- `mapping_version`: Mapping version to use (form field, default: "v1")

**Response:**

- ZIP file containing individual marksheet PDFs

### `GET /mapping-versions`

Get available mapping versions.

**Response:**

```json
{
  "versions": ["v1", "v2"]
}
```

### `POST /pdf-fields`

Extract field names from a PDF template (debugging utility).

**Request:**

- `pdf_template`: PDF file (multipart form-data)

**Response:**

```json
{
  "fields": ["student_name", "gr_no", "english", ...]
}
```

## Updating for New Excel/PDF Formats

### When Excel column names change:

1. Open `app/mappings/mapping_v1.json`
2. Update the keys in `excel_to_pdf` and `remarks` sections
3. Update `validation.numeric_fields` if needed

### When PDF field names change:

1. Open `app/mappings/mapping_v1.json`
2. Update the values in `excel_to_pdf`, `remarks`, and `metadata_to_pdf` sections

### When adding new subjects:

1. Add the Excel column name to PDF field mapping in `excel_to_pdf`
2. If marks validation is needed, add to `validation.numeric_fields`

### Creating a new mapping version:

1. Copy `mapping_v1.json` to `mapping_v2.json`
2. Update the `version` field
3. Make your changes
4. The new version will be automatically available via the API

See `app/mappings/README.md` for detailed mapping documentation.

## Excel File Requirements

- Must have a sheet named as specified in mapping (default: "Marksheets")
- Metadata in cells A1:B2 (configurable)
- Headers in row 4 (configurable)
- Data starting from row 5 (configurable)

## PDF Template Requirements

- Must be a fillable PDF form
- Field names must match those specified in the mapping
- Checkbox fields for remarks

## Validation Rules

All validation rules are configurable in the mapping file:

- **Unique field**: Ensures no duplicate values (e.g., Gr_No)
- **Numeric fields**: Validates that specified fields contain numbers
- **Single remark**: Ensures only one remark checkbox is selected
- **Percentage check**: Warns if percentage doesn't match calculated value

## Error Handling

The API returns detailed error messages:

- **400**: Bad request (invalid files, parsing errors)
- **422**: Validation errors (with row-level details)
- **500**: Server errors (PDF generation failures)
