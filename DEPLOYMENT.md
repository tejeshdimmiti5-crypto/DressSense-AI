# Production deployment guide

DressSense AI has two independently deployed parts: a FastAPI API and a Vite static frontend. The backend stores SQLite data and uploaded images on disk, so production must use persistent storage.

## 1. Render Blueprint (prepared, not deployed)

The root-level `render.yaml` defines:

- `dresssense-api`: Docker web service, Starter plan, Singapore region.
- A 1 GB persistent disk mounted at `/data`.
- SQLite database at `/data/dresssense.db`.
- Private uploads at `/data/uploads`.
- A generated `JWT_SECRET`.
- `dresssense-web`: static Vite frontend.
- Frontend API URL and backend CORS origin wired from the two Render service hosts.

The Blueprint is configured to read branch `feature/dresssense-completion`; automatic sync is disabled. It has not created any services yet. Render requires billing information before it will plan/apply the paid Starter backend service. Review the exact current charge in the Render Dashboard before approving a sync. Do not approve unless you intend to create the paid backend and persistent disk.

Blueprint dashboard: https://dashboard.render.com/blueprint/exs-dcdcerrl550s73d058bg

The Blueprint deliberately leaves `FAL_KEY` unsynced. Add it privately to the backend service after deployment if you want to enable paid virtual try-on. Never put it in a frontend variable.

## 2. Manual backend deployment (alternative to the Blueprint)

If creating the backend manually, use these settings:

- Runtime: Docker
- Root directory / Docker build context: `backend`
- Dockerfile path relative to that root: `Dockerfile`
- Health check path: `/health`
- Persistent disk mount path: `/data` (at least 1 GB)

Set the following environment variables:

| Variable | Value |
|---|---|
| `DATABASE_PATH` | `/data/dresssense.db` |
| `UPLOAD_DIR` | `/data/uploads` |
| `JWT_SECRET` | Generate a unique, long random secret in the hosting dashboard |
| `TOKEN_MINUTES` | `720` (or your chosen session lifetime) |
| `TRYON_DAILY_LIMIT` | `5` |
| `CORS_ORIGINS` | Exact deployed frontend origin |
| `FAL_KEY` | Optional; add privately only when enabling paid try-on |

Do not use an ephemeral filesystem for the database or uploads. Back up the persistent disk regularly. Never commit production secrets to Git.

## 3. Manual frontend deployment (alternative to the Blueprint)

Create a static site from the same repository:

- Root directory: `frontend`
- Build command: `npm ci && npm run build`
- Publish directory: `dist`
- Build environment variable: `VITE_API_URL` = the public backend URL

The frontend normalizes a host-only value to HTTPS, but using the complete HTTPS URL is recommended. Rebuild the frontend whenever the backend URL changes.

## 4. Enable virtual try-on

Virtual try-on uses the paid fal.ai FASHN v1.6 queue API. Add `FAL_KEY` only to the backend service environment. Never create a `VITE_FAL_KEY` variable or expose the provider key to the browser.

The authenticated `GET /api/try-on/status` endpoint reports whether the provider is configured. Without `FAL_KEY`, accounts, wardrobe management, recommendations, and colour matching remain available, while image generation stays disabled.

Before enabling public access, review fal.ai pricing and image retention/privacy terms. The app asks users for consent before sending photos to the provider and applies a per-account daily generation quota.

## 5. Production smoke-test checklist

After the services are deployed:

1. Open backend `/health` and confirm `status: ok`.
2. Register a new account and sign in.
3. Add, edit, search, and delete a wardrobe item.
4. Confirm a second account cannot access the first account's wardrobe records or uploaded images.
5. Generate an outfit recommendation and a colour palette.
6. Confirm the frontend reports the API as connected.
7. When `FAL_KEY` is configured, confirm try-on reports provider readiness.
8. Submit one test try-on using images you have permission to process; confirm the job completes and the private result can be loaded.

CI does not replace these live checks. No production smoke test can be reported as passed until the services are deployed and tested.

## 6. Remaining production work

The current implementation is suitable for a controlled demo, not an unrestricted public launch. Before opening registration broadly:

- Add email verification and password-reset delivery.
- Add edge/API rate limiting and monitoring.
- Configure backups and test restoration.
- Consider managed PostgreSQL and shared object storage before running multiple backend instances.
- Review provider privacy/retention terms and obtain clear user consent.
- Configure a custom domain and verify HTTPS.
- Run the full live smoke-test checklist above.

AI try-on is a visual approximation, not a guarantee of size, fit, or fabric behaviour.
