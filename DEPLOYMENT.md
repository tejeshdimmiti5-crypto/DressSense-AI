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

- The backend uses `/tmp/dresssense.db` and `/tmp/dresssense-uploads`. Render Free has no persistent disk; data and uploaded photos can disappear when the instance restarts or spins down.
- The free backend can spin down after inactivity, so the first request may be slow.
- The application currently uses SQLite directly. The Neon Postgres project prepared for this project is **not yet wired into the backend**. Do not assume Neon is storing accounts or wardrobe data until the database adapter migration is completed and verified.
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
| `DATABASE_PATH` | `/tmp/dresssense.db` |
| `UPLOAD_DIR` | `/tmp/dresssense-uploads` |
| `JWT_SECRET` | Generate a unique secret in the hosting dashboard |
| `TRYON_DAILY_LIMIT` | `5` |
| `CORS_ORIGINS` | Exact deployed frontend origin |
| `FAL_KEY` | Optional; backend only, paid provider usage |

## Frontend configuration

- Root directory: `frontend`
- Build command: `npm ci && npm run build`
- Publish directory: `dist`
- `VITE_API_URL`: the public HTTPS backend URL

## Durable production deployment — not yet ready

A durable no-cost architecture is being prepared using an external Postgres database and object storage. A Neon Free project named `dresssense-ai` has been created in the Singapore region. However, the current backend still uses direct SQLite calls and local file storage; the Postgres adapter and durable image-storage integration are not implemented yet.

Before calling the project production-ready, complete and verify:

1. Migrate backend persistence from SQLite to Neon Postgres, including user, wardrobe, upload metadata and try-on jobs.
2. Move uploaded and generated images to durable object storage (or another persistence layer) and verify account-scoped access.
3. Add safe connection pooling, migrations, backup/restore guidance and storage quotas.
4. Deploy the free backend and frontend only after the persistence migration passes CI.
5. Configure `FAL_KEY` privately only if paid try-on generation is desired.
6. Run live end-to-end tests for registration, login, isolation between accounts, upload/download, wardrobe CRUD, recommendations, color matching and (if enabled) a real try-on job.

The Neon project is currently provisioned but has not been connected to this application. No paid Render resources have been created.
