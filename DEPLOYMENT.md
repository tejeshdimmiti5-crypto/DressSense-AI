# Production deployment guide

DressSense AI has two independently deployed parts: a FastAPI API and a Vite static frontend. The backend must use persistent storage because SQLite and uploaded images are stored on disk.

## 0. Render Blueprint (prepared)

A root-level `render.yaml` now defines the backend Docker service, a 1 GB persistent disk mounted at `/data`, and the frontend static site. It also wires the frontend host into backend CORS and the backend host into the frontend API URL. The blueprint is configured for Singapore and automatic sync is disabled.

To use it, open the Render Dashboard and review the DressSense Blueprint sync. The backend uses the paid Starter service plan because Render persistent disks are not available on its free web-service plan. Render reported that payment information is required before it can plan/apply this backend service. Review the exact charge in Render before approving the sync; no services have been created by this setup yet. The static frontend uses Render's default static-site plan.

The blueprint leaves `FAL_KEY` unsynced so you can add it privately in the backend service Environment page after deployment. A generated `JWT_SECRET` is configured by the blueprint.

## 1. Deploy the backend

Create a Docker web service from this repository and configure its build paths to match the backend Dockerfile.

- Root directory / Docker build context: `backend`
- Dockerfile path (relative to the root directory): `Dockerfile`

The backend Dockerfile copies `requirements.txt` and `app/` from its build context, so using the repository root as the context will fail.
- Health check path: `/health`
- Attach a persistent disk at `/var/data`

Set these backend environment variables:

| Variable | Value |
|---|---|
| `DATABASE_PATH` | `/var/data/dresssense.db` |
| `UPLOAD_DIR` | `/var/data/uploads` |
| `JWT_SECRET` | Generate a unique, long random secret in the hosting dashboard |
| `TOKEN_MINUTES` | `720` |
| `TRYON_DAILY_LIMIT` | `5` |
| `CORS_ORIGINS` | Exact frontend origin, for example `https://your-frontend.example` |
| `FAL_KEY` | Add your fal.ai key when ready; keep it backend-only |

Do not use an ephemeral filesystem for the database or uploads. Back up the persistent disk regularly. Do not commit production secrets to Git.

## 2. Deploy the frontend

Create a static site from the same repository.

- Root directory: `frontend`
- Build command: `npm install && npm run build`
- Publish directory: `dist`
- Build environment variable: `VITE_API_URL` = the public backend URL, without a trailing slash

After changing `VITE_API_URL`, rebuild the frontend because Vite embeds this value at build time.

## 3. Enable virtual try-on

Virtual try-on uses the paid fal.ai FASHN v1.6 queue API. Add `FAL_KEY` only to the backend service environment. Never create a `VITE_FAL_KEY` variable or expose the provider key to the browser.

The app reports provider readiness through the authenticated `GET /api/try-on/status` endpoint. Without `FAL_KEY`, the rest of the app (accounts, wardrobe, recommendations, and colour matching) remains available, while paid image generation is disabled.

Before enabling public access, review fal.ai pricing and image retention/privacy terms. The app asks users for consent before sending photos to the provider and applies a per-account daily generation quota.

## 4. Smoke-test checklist

1. Open `/health` on the backend and confirm `status: ok`.
2. Register a new account and sign in.
3. Add, search, and delete a wardrobe item.
4. Generate an outfit recommendation and a colour palette.
5. Confirm the frontend reports the API as connected.
6. When `FAL_KEY` is configured, confirm the try-on page reports the provider as ready.
7. Submit one test try-on using images you have permission to process; confirm the queued job completes and the result can be downloaded.
8. Confirm a second account cannot access the first account's uploaded images or wardrobe records.

## 5. Important production limitations

- The current database is SQLite; use a persistent disk and backups. For higher traffic or multiple backend instances, migrate to managed PostgreSQL and shared object storage before scaling horizontally.
- Email verification and password-reset delivery are not implemented.
- Add edge/API rate limiting and monitoring before opening registration to the public.
- Real provider inference cannot be validated by CI alone; it requires a valid fal.ai key and a live provider request.
- AI try-on is a visual approximation, not a guarantee of size, fit, or fabric behaviour.
