# Marksheet Generator Frontend

A React-based frontend for the marksheet generation system.

## Architecture

This frontend follows a **strict separation of concerns**:

- **UI Only** - This application handles ONLY user interface
- **No file processing** - All Excel/PDF processing happens on the backend
- **No business logic** - Just uploads files and displays results

## Tech Stack

- React 18
- TypeScript
- Vite (build tool)
- Axios (HTTP client)
- react-dropzone (file uploads)

## Quick Start

### 1. Install Dependencies

```bash
cd frontend
npm install
```

### 2. Start Development Server

```bash
npm run dev
```

The frontend will be available at `http://localhost:5173`

### 3. Ensure Backend is Running

The frontend requires the backend API to be running on `http://localhost:8000`.

See `../backend/README.md` for backend setup instructions.

## Project Structure

```
frontend/
├── src/
│   ├── main.tsx              # Application entry point
│   ├── App.tsx               # Main application component
│   ├── api.ts                # Backend API client
│   ├── index.css             # Global styles
│   └── components/
│       ├── FileDropzone.tsx  # File upload component
│       ├── MappingSelector.tsx # Mapping version dropdown
│       ├── ProgressIndicator.tsx # Progress bar
│       └── StatusMessage.tsx # Success/error messages
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
└── README.md
```

## UI Flow

1. **Upload Excel file** - Drag and drop or click to browse
2. **Upload PDF template** - Must be a fillable PDF form
3. **Select mapping version** (optional) - Defaults to v1
4. **Click Generate** - Files are sent to backend
5. **Progress indicator** - Shows upload and generation progress
6. **Auto-download** - ZIP file downloads automatically

## API Communication

All API calls are handled in `src/api.ts`:

- `GET /mapping-versions` - Fetch available mapping versions
- `POST /generate-marksheets` - Upload files and generate PDFs
- `POST /pdf-fields` - Debug utility to extract PDF field names

## Development

### Building for Production

```bash
npm run build
```

Output will be in the `dist/` directory.

### Linting

```bash
npm run lint
```

## Design Principles

1. **No hardcoded field names** - UI doesn't know about specific Excel columns or PDF fields
2. **Backend-driven** - Available mapping versions come from the backend
3. **Clear feedback** - Progress, success, and error states are clearly displayed
4. **Simple UX** - Three-step process with minimal cognitive load

## Customization

### Styling

All styles are in `src/index.css`. The design uses CSS custom properties for easy theming.

### API URL

In development, requests are proxied to `localhost:8000` (configured in `vite.config.ts`).

For production, update the `API_BASE_URL` in `src/api.ts`.
