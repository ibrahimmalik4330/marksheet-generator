# Marksheet Generator

A local-only web application that converts Excel spreadsheets into individual student marksheet PDFs, then bundles them into a downloadable ZIP file.

## 🎯 Key Features

- **Change-tolerant architecture**: Excel columns and PDF fields are defined in configuration files, not code
- **Local-only processing**: All data stays on your machine - no cloud services
- **Fillable PDF support**: Works with PDF templates that have named form fields
- **Detailed validation**: Row-level error messages for data issues
- **Mapping versions**: Support for multiple Excel/PDF format configurations

## 🏗️ Architecture

```
┌─────────────────┐         ┌─────────────────────────────────────┐
│    Frontend     │         │              Backend                │
│  (React + TS)   │ ──API── │           (FastAPI)                 │
│                 │         │                                     │
│  • File Upload  │         │  • Excel Parsing (openpyxl)         │
│  • Progress UI  │         │  • Validation                       │
│  • ZIP Download │         │  • PDF Generation (pypdf)           │
│                 │         │  • ZIP Creation                     │
└─────────────────┘         └─────────────────────────────────────┘
        │                                   │
        │                                   │
        ▼                                   ▼
    UI ONLY                      ALL BUSINESS LOGIC
    No file processing           Schema-driven, mapping-based
```

### Separation of Concerns

| Layer    | Responsibility                             | Technologies                     |
| -------- | ------------------------------------------ | -------------------------------- |
| Frontend | UI only, file upload, progress display     | React, TypeScript, Vite, Axios   |
| Backend  | All processing, validation, PDF generation | FastAPI, Python, openpyxl, pypdf |
| Config   | Field name definitions, validation rules   | JSON mapping files               |

## 📁 Project Structure

```
marksheet-generator/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI endpoints
│   │   ├── excel_parser.py      # Schema-driven Excel parsing
│   │   ├── pdf_generator.py     # Mapping-driven PDF generation
│   │   ├── validator.py         # Data validation
│   │   ├── mappings/
│   │   │   ├── mapping_v1.json  # Version 1 field mapping
│   │   │   ├── mapping_v2.json  # Version 2 field mapping
│   │   │   └── README.md        # Mapping documentation
│   │   └── utils/
│   │       └── mapping_loader.py
│   ├── requirements.txt
│   └── README.md
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Main application
│   │   ├── api.ts               # Backend API client
│   │   └── components/          # UI components
│   ├── package.json
│   └── README.md
│
└── README.md                    # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- npm or yarn

### 1. Start the Backend

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend will be available at `http://localhost:8000`

### 2. Start the Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Frontend will be available at `http://localhost:5173`

### 3. Use the Application

1. Open `http://localhost:5173` in your browser
2. Upload an Excel file with student data
3. Upload a fillable PDF template
4. (Optional) Select a mapping version
5. Click "Generate Marksheets"
6. Download the ZIP file with all marksheet PDFs

## 📄 Excel File Format

### Sheet Name

`Marksheets` (configurable in mapping)

### Metadata

| Cell | Content                                      |
| ---- | -------------------------------------------- |
| A1   | "Examination Name" (label)                   |
| B1   | Actual exam name (e.g., "Monthly Test 2026") |
| A2   | "Max Marks" (label)                          |
| B2   | Maximum marks (e.g., 500)                    |

### Headers (Row 4)

| Column                    | Purpose                              |
| ------------------------- | ------------------------------------ |
| Gr_No                     | Student registration number (unique) |
| Student_Name              | Student's name                       |
| Father_Name               | Father's name                        |
| English                   | English marks                        |
| Maths                     | Maths marks                          |
| Science                   | Science marks                        |
| Urdu                      | Urdu marks                           |
| Total_Obtained            | Total marks                          |
| Percentage                | Calculated percentage                |
| Remarks_Excellent         | TRUE/FALSE                           |
| Remarks_Good              | TRUE/FALSE                           |
| Remarks_Needs_Improvement | TRUE/FALSE                           |

### Data Rows (Row 5+)

One row per student with values in each column.

## 📋 PDF Template Requirements

1. Must be a **fillable PDF form** (AcroForm)
2. Field names must match those specified in the mapping config:
   - `gr_no` - Text field for GR number
   - `student_name` - Text field for student name
   - `father_name` - Text field for father's name
   - `english`, `maths`, `science`, `urdu` - Text fields for marks
   - `total` - Text field for total marks
   - `percentage` - Text field for percentage
   - `remark_excellent`, `remark_good`, `remark_needs_improvement` - Checkboxes

## 🔧 Changing Excel/PDF Formats

This is the key feature of the system. **You never need to modify code** to support new formats.

### When Excel column names change:

1. Open `backend/app/mappings/mapping_v1.json`
2. Update the keys in `excel_to_pdf` section
3. Restart the backend

### When PDF field names change:

1. Open `backend/app/mappings/mapping_v1.json`
2. Update the values in `excel_to_pdf` section
3. Restart the backend

### When adding a new subject:

1. Add to Excel file: new column (e.g., "Computer")
2. Add to PDF template: new field (e.g., "computer")
3. Update mapping file:
   ```json
   "excel_to_pdf": {
     ...
     "Computer": "computer"
   }
   ```
4. If numeric validation needed, add to `validation.numeric_fields`

### Creating a new mapping version:

1. Copy `mapping_v1.json` to `mapping_v3.json`
2. Update the `version` field
3. Make your changes
4. The new version automatically appears in the UI dropdown

See `backend/app/mappings/README.md` for detailed documentation.

## 🧪 Validation Rules

All validation is configurable in the mapping file:

| Rule             | Description                                    |
| ---------------- | ---------------------------------------------- |
| Unique field     | No duplicate Gr_No values                      |
| Numeric fields   | Marks must be valid numbers                    |
| Single remark    | Only ONE remark checkbox can be TRUE           |
| Percentage check | Warning if calculated percentage doesn't match |

## 📡 API Reference

### `GET /mapping-versions`

Returns available mapping versions.

### `POST /generate-marksheets`

Generates marksheet PDFs.

**Request (multipart/form-data):**

- `excel_file` - Excel file
- `pdf_template` - PDF template
- `mapping_version` - Optional, defaults to "v1"

**Response:** ZIP file with individual PDFs

### `POST /pdf-fields`

Debug utility to extract field names from a PDF.

**Request:** PDF file
**Response:** List of field names

## 🛡️ Design Principles

1. **No hardcoded field names** - All field names come from mapping configs
2. **Separation of concerns** - Frontend handles UI, backend handles processing
3. **Clear error messages** - Row-level validation errors for debugging
4. **Change tolerance** - New formats require only config changes
5. **Local-first** - No cloud services, no internet required

## 📝 License

MIT License
