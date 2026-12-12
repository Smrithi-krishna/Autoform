# FormBridge — Milestone 1

Document upload and PDF text extraction for FormBridge. This milestone includes
the React/Vite upload page and a FastAPI service that extracts text from
application and instruction PDFs with PyMuPDF.

## Requirements

- Python 3.10 or later
- Node.js 18 or later and npm

## Install

From the project root, create and activate a Python virtual environment, then
install the backend dependencies:

### Windows PowerShell

```powershell
py -3 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

### macOS / Linux

```sh
python3 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install -r backend/requirements.txt
```

Install the frontend dependencies:

```sh
cd frontend
npm install
cd ..
```

## Run locally

Start the backend from the project root in one terminal:

```sh
python -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal:

```sh
cd frontend
npm run dev
```

Open the Vite URL printed in the terminal (normally
`http://127.0.0.1:5173`). The frontend defaults to the backend at
`http://127.0.0.1:8000`. To change it, copy `frontend/.env.example` to
`frontend/.env` and set `VITE_API_BASE_URL`; restart Vite after changing it.

The backend permits the Vite development origins on ports 5173 and 5174. It
accepts application PDFs at `POST /api/documents/upload`, instruction PDFs at
`POST /api/documents/instructions`, and provides extracted text at
`GET /api/documents/application/{document_id}/text` and
`GET /api/documents/instructions/{document_id}/text`. Use the multipart field
name `file`. `GET /health` checks service availability.

Uploaded PDFs are stored under a randomly generated name in a temporary
directory for the life of the backend process. Original filenames are returned
as metadata; document contents are not logged. The temporary directory is
removed when the backend shuts down. Document metadata and extracted text are
held in memory, so documents cannot be retrieved after a backend restart.

## Tests and production build

Run the backend tests from the project root with the backend virtual
environment activated:

```sh
python -m pytest backend/tests
```

Build the frontend:

```sh
cd frontend
npm run build
```
