# DressSense AI — deployment guide

## Free demo deployment (no paid Render resources)

The repository includes a Render Blueprint for a free demo deployment:

- `dresssense-api`: Render Free Docker web service in Singapore.
- `dresssense-web`: Render static site built from `frontend/`.
- The frontend API URL and backend CORS origin are wired from the two service hosts.
- A generated `JWT_SECRET` is configured by Render.
- `FAL_KEY` is optional and must be added privately to the backend only.

### Important free-tier limitations

This configuration is for a portfolio/demo deployment, not durable production use:

- Configure Neon using `DATABASE_URL` for durable relational data. Without it, the backend falls back to `/tmp/dresssense.db`.
- Configure an S3-compatible private bucket (for example Cloudflare R2) using the `S3_*` settings below for durable images. Without those settings, the backend falls back to `/tmp/dresssense-uploads`, which can disappear when the instance restarts or spins down.
- The free backend can spin down after inactivity, so the first request may be slow.
- The backend supports PostgreSQL through `DATABASE_URL` and retains SQLite as a local fallback. Configure the Neon connection string privately as the backend's `DATABASE_URL` before applying the Blueprint.
- Virtual try-on calls fal.ai FASHN v1.6 paid inference. Free hosting does not make provider inference free. Keep `FAL_KEY` unset unless you intentionally choose to pay for those calls.
- Do not use this temporary demo deployment for real personal photos or important wardrobe data.

Render's published free service allowance is 750 instance hours per workspace/month; free services spin down after 15 idle minutes. See [Render's free FastAPI hosting details](https://render.com/hosting/fastapi).

## Apply the free demo Blueprint

1. Open the [DressSense AI Blueprint](https://dashboard.render.com/blueprint/exs-dcdcerrl550s73d058bg).
2. Review the plan. Confirm that both services use the Free/static offerings and that no paid disk or paid compute is included.
3. Apply only if the plan shows no paid resources.
4. After the services are created, copy the public frontend and backend URLs.
5. Open the backend `/health` endpoint and confirm `status: ok`.
6. Open the frontend and test registration, login, wardrobe CRUD, recommendations and color matching.
7. Test data persistence only as a demo limitation: restart/spin-down may erase SQLite and uploaded files.

## Backend configuration

The backend Docker context is `backend/`, Dockerfile is `backend/Dockerfile`, and health check is `/health`.

| Variable | Demo value |
|---|---|
| `DATABASE_URL` | Neon PostgreSQL connection string (private backend secret) |
| `DATABASE_PATH` | `/tmp/dresssense.db` (SQLite fallback only) |
| `UPLOAD_DIR` | `/tmp/dresssense-uploads` (local fallback only) |
| `S3_ENDPOINT_URL` | Set manually in the backend dashboard: private S3-compatible endpoint |
| `S3_BUCKET` | Set manually: private bucket name |
| `S3_ACCESS_KEY_ID` | Set manually: bucket access key |
| `S3_SECRET_ACCESS_KEY` | Set manually: bucket secret |
| `S3_REGION` | Optional; defaults to `auto` for Cloudflare R2 |
| `JWT_SECRET` | Generate a unique secret in the hosting dashboard |
| `TRYON_DAILY_LIMIT` | `5` |
| `CORS_ORIGINS` | Exact deployed frontend origin |
| `FAL_KEY` | Optional; backend only, paid provider usage |

### Private object-storage setup

Create a private S3-compatible bucket in your storage provider's dashboard, generate a bucket-scoped access key with only the required object read/write permissions, and enter the five `S3_*` values in the backend service's environment settings. Never put these values in the frontend or commit them to Git. The API proxies image downloads through account-authenticated routes; the bucket itself should not be public.

## Frontend configuration

- Root directory: `frontend`
- Build command: `npm ci && npm run build`
- Publish directory: `dist`
- `VITE_API_URL`: the public HTTPS backend URL

## Durable production deployment — not yet ready

A durable no-cost architecture is being prepared using an external Postgres database and object storage. A Neon Free project named `dresssense-ai` has been created in the Singapore region. The backend supports PostgreSQL via `DATABASE_URL` and private S3-compatible object storage via `S3_*` environment variables. The Neon schema has been initialized. An actual object-storage bucket and credentials still need to be configured in the provider dashboard.

Before calling the project production-ready, complete and verify:

1. Configure Neon’s connection string privately as the backend `DATABASE_URL`, then verify PostgreSQL startup and CRUD against the deployed service.
2. Create a private S3-compatible bucket, configure the `S3_*` environment variables, and verify account-scoped upload/download.
3. Add safe connection pooling, migrations, backup/restore guidance and storage quotas.
4. Deploy the free backend and frontend only after the persistence migration passes CI.
5. Configure `FAL_KEY` privately only if paid try-on generation is desired.
6. Run live end-to-end tests for registration, login, isolation between accounts, upload/download, wardrobe CRUD, recommendations, color matching and (if enabled) a real try-on job.

The Neon project and schema are provisioned; set its connection string privately as `DATABASE_URL` to connect the deployed backend. No object-storage bucket has been created from this workspace, and no paid Render resources have been created.
