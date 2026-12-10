# DressSense AI

AI-assisted personal styling and digital wardrobe. Monorepo with a React/Vite frontend and FastAPI backend.

## Features
- Outfit recommendations by occasion, style, weather and wardrobe inventory
- Persistent SQLite wardrobe CRUD
- Colour palette matching
- Health endpoint and API tests
- Docker Compose for local development

## Run locally

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Set `VITE_API_URL=http://localhost:8000` in `frontend/.env.local` if needed.

## API
- `GET /health`
- `GET /api/wardrobe`
- `POST /api/wardrobe`
- `PATCH /api/wardrobe/{item_id}`
- `DELETE /api/wardrobe/{item_id}`
- `POST /api/recommendations`
- `POST /api/color-match`

## Deployment
Deploy `backend` as a Python web service with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Deploy `frontend` as a Vite static site with build command `npm ci && npm run build`, output `dist`, and `VITE_API_URL` set to the backend URL. Configure CORS with `CORS_ORIGINS`.

## Scope note
Recommendations are deterministic and rule-based in this MVP. Real generative virtual try-on and image understanding require a configured model/provider and are not represented as active features yet.
