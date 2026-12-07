# Installation and running

Requirements: Python 3.11+, Node.js 20+ and npm. The default Python install includes FastAPI and
Google ID-token verification. Install the optional `ml` extra to enable tree model comparisons.

## Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
uvicorn quantforge.api.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for OpenAPI and `/api/health` for service status.

## Dashboard

```powershell
cd frontend
npm install
npm run dev
```

Visit `http://127.0.0.1:5173`. Vite proxies `/api` to the local backend.

For AI model comparisons and the optional PyTorch MLP builder, install
`python -m pip install -e ".[ml]"`. The API reports a clear setup message if the models are not
installed.
