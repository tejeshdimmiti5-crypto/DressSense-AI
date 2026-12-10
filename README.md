# DressSense AI

A personal fashion studio with account-scoped wardrobes, outfit recommendations, image uploads and colour matching. React + TypeScript frontend, FastAPI backend and SQLite persistence.

## Current capabilities

- Email/password registration and sign-in using Argon2 password hashes and signed JWT sessions.
- User-scoped wardrobe CRUD; one account cannot read or modify another account's items.
- Private JPEG, PNG and WebP image uploads (8 MB limit, content signature checks).
- Outfit suggestions based on occasion, style, weather and wardrobe pieces.
- Rule-based colour palette suggestions.
- Docker Compose with persistent database and image storage.
- GitHub Actions checks for backend tests and frontend production build.

## Run locally

Create a strong secret and configure the backend:

```bash
# from repository root; use a unique random value and keep it private
cp .env.example .env
```

Set `JWT_SECRET` in `.env` to a long random value. Then:

```bash
docker compose up --build
```

Open the frontend at http://localhost:8080 and the API docs at http://localhost:8000/docs.

### Run without Docker

Backend:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Set JWT_SECRET and optionally DATABASE_PATH / UPLOAD_DIR / CORS_ORIGINS
uvicorn app.main:app --reload
```

Frontend (in another terminal):

```bash
cd frontend
npm install
# Set VITE_API_URL=http://localhost:8000 in frontend/.env.local
npm run dev
```

## API overview

- `GET /health`
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET|POST /api/wardrobe`, `PATCH|DELETE /api/wardrobe/{id}` (Bearer token required)
- `POST /api/uploads`, `GET /api/uploads/{filename}` (private, Bearer token required)
- `POST /api/recommendations`
- `POST /api/color-match`
- `GET /api/try-on/status` (reports provider readiness)

## Environment

| Variable | Purpose |
|---|---|
| `JWT_SECRET` | Required signing secret for sessions; never commit it |
| `DATABASE_PATH` | SQLite database path |
| `UPLOAD_DIR` | Persistent image upload directory |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `TOKEN_MINUTES` | Session lifetime in minutes |
| `VITE_API_URL` | Backend URL baked into the frontend build |

## Deployment notes

Deploy the backend as a persistent web service and mount a persistent disk for both `DATABASE_PATH` and `UPLOAD_DIR`. Set `JWT_SECRET` to a strong secret and set `CORS_ORIGINS` to the exact deployed frontend origin. Deploy the frontend as a static Vite site with build command `npm install && npm run build`, output directory `dist`, and `VITE_API_URL` set to the backend URL. Rebuild the frontend whenever that URL changes.

## Virtual try-on: honest status

The app currently provides wardrobe image upload, but it does **not** yet perform garment transfer or generate try-on images. A real try-on model/provider must be selected, credentials configured, and its request/response contract implemented and tested. The `/api/try-on/status` endpoint makes this dependency explicit; no mock result is presented as a real try-on.

Before production, also configure HTTPS, backups, rate limiting, email verification/password reset, monitoring, and a managed database/object store appropriate to expected traffic.
