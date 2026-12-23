# DressSense AI

A personal fashion studio with account-scoped wardrobes, outfit recommendations, image uploads and colour matching. React + TypeScript frontend, FastAPI backend and SQLite persistence.

The active application is in `frontend/` and `backend/`. The older `client/` directory is a legacy starter and is not used by CI, Docker Compose or the deployment instructions.

## Current capabilities

- Email/password registration and sign-in using Argon2 password hashes and signed JWT sessions.
- User-scoped wardrobe CRUD; one account cannot read or modify another account's items.
- Private JPEG, PNG and WebP image uploads (8 MB limit, content signature checks).
- Per-account daily inference quota to limit unexpected provider spend.
- Real virtual try-on integration with fal.ai FASHN v1.6, queue submission, status polling and private result storage (requires a paid fal.ai account/API key).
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

## Virtual try-on setup and usage

The web app uses fal.ai's hosted FASHN v1.6 model through the backend. `server/` is a separate, optional self-hosted GPU service; the web app does not call it.

1. Create a fal.ai account, add billing and create an API key. Generation is paid (listed at about $0.075 per image; check current pricing).
2. Set `FAL_KEY` on the **backend only**: in `.env` for Docker Compose, or in the `dresssense-api` environment on Render. Never put it in the frontend or commit it.
3. On Render, check that `CORS_ORIGINS` on the API is the frontend's `*.onrender.com` hostname and `VITE_API_URL` on the static site is the API's. Rebuild the static site after changing `VITE_API_URL`.
4. Check `GET /health`: it should report `"try_on_configured": true`.
5. Sign in, open **Virtual try-on**, choose a person photo and a garment photo (JPEG, PNG or WebP), accept the consent box and generate. Download the result from the same page.

Photos over 8 MB are resized in the browser. If generation takes more than about four minutes, **Check again** resumes the same job without submitting a new one, as long as the page stays open. Without S3 storage and `DATABASE_URL`, the free Render tier loses uploads and results when it restarts.

## API overview

- `GET /health`
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET|POST /api/wardrobe`, `PATCH|DELETE /api/wardrobe/{id}` (Bearer token required)
- `POST /api/uploads`, `GET /api/uploads/{filename}` (private, Bearer token required)
- `POST /api/recommendations`
- `POST /api/color-match`
- `GET /api/try-on/status` (reports provider readiness)
- `POST /api/try-on` (queues a paid FASHN v1.6 job; authenticated)
- `GET /api/try-on/{request_id}` (polls and returns a private generated image; authenticated)

## Environment

| Variable | Purpose |
|---|---|
| `JWT_SECRET` | Required signing secret for sessions; never commit it |
| `FAL_KEY` | Optional fal.ai API key for paid FASHN virtual try-on; backend only |\n| `GEMINI_API_KEY` | Optional Google Gemini API key for AI outfit recommendations and clothing-image analysis; backend only |\n| `GEMINI_MODEL` | Gemini model name (default `gemini-2.5-flash`) |
| `TRYON_DAILY_LIMIT` | Per-account daily paid try-on limit (default 5) |
| `DATABASE_PATH` | SQLite database path |
| `UPLOAD_DIR` | Persistent image upload directory |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `TOKEN_MINUTES` | Session lifetime in minutes |
| `VITE_API_URL` | Backend URL baked into the frontend build |

## Deployment notes

Deploy the backend as a Docker service using `backend/` as the build context (the Dockerfile expects `requirements.txt` and `app/` at the context root). Set `JWT_SECRET` to a strong unique secret and set `CORS_ORIGINS` to the exact deployed frontend origin. Deploy the frontend as a static Vite site with build command `npm ci && npm run build`, output directory `dist`, and `VITE_API_URL` set to the backend URL. Rebuild the frontend whenever that URL changes.\n\n**Important for free hosting:** the current Render free web-service configuration has no persistent disk. The configured `/tmp` SQLite database and local upload directory are ephemeral and can be lost on restart/redeploy. Do not use this configuration for production user data. Before public use, configure managed PostgreSQL with `DATABASE_URL` and private S3-compatible object storage with all four `S3_*` connection values (`S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`; set `S3_REGION` when required). The backend stores object keys under `uploads/` and serves images only after checking the signed-in account's ownership. Keep the bucket private. Never commit credentials.\n\nDo not point a live deployment at a new empty database as a shortcut. Back up the existing SQLite database and upload directory, migrate users/wardrobe/upload metadata, copy each referenced image to the new private bucket, verify row counts and image reads, and only then schedule a controlled cutover. Preserve the old backup until rollback is no longer needed. The repository does not currently automate this production data migration.

## Virtual try-on

The frontend accepts a person photo and a garment photo. The backend verifies that both uploads belong to the signed-in account, submits them as base64 data URIs to the fal.ai `fal-ai/fashn/tryon/v1.6` queue, polls the returned provider URLs, downloads the generated image, and stores the result as a private account-owned upload. The provider key is never exposed to the browser.

Set `FAL_KEY` on the backend to enable generation. Without it, the app reports the feature as unavailable and does not return a fake result. Each generation is a paid third-party inference request; review current fal.ai pricing and data-retention terms before enabling it for users. Users should upload only photos they have the right to use and consent to process.

## Production hardening still required

Before a public launch, configure HTTPS, a strong unique JWT secret, persistent database and image storage, backups, rate limiting and usage quotas (especially for paid inference), email verification/password reset, monitoring, and a managed database/object store. Review provider privacy/retention terms and add clear user consent before sending photos to the provider.
