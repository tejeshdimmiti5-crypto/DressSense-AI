# DressSense AI inference service

This service connects the browser upload flow to **FASHN VTON v1.5**. It runs locally or on a separately provisioned GPU machine; it is not a serverless/Vercel function.

## Requirements

- Python 3.10–3.12 (the upstream package currently declares support for Python 3.10, 3.11, and 3.12)
- NVIDIA GPU with CUDA for practical inference; CPU mode is supported by the upstream pipeline but will be much slower
- About 2 GB of FASHN model weights, plus the human-parser weights downloaded on first use
- Review the upstream model and third-party component licenses before commercial use

## Install

From the repository root:

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r server/requirements.txt
git clone https://github.com/fashn-AI/fashn-vton-1.5.git server/.cache/fashn-vton-1.5
python server/.cache/fashn-vton-1.5/scripts/download_weights.py --weights-dir ./server/weights
```

The model weights are not stored in this repository. Keep `server/weights` out of Git.

## Run

From the repository root:

```bash
FASHN_WEIGHTS_DIR=./server/weights uvicorn server.main:app --host 127.0.0.1 --port 8000
```

On Windows PowerShell:

```powershell
$env:FASHN_WEIGHTS_DIR = ".\\server\\weights"
python -m uvicorn server.main:app --host 0.0.0.0 --port 8000
```

Health check: `GET http://localhost:8000/health`.

The frontend defaults to `http://localhost:8000`. Set `VITE_TRYON_API_URL` in the client environment when the API runs elsewhere. Restart Vite after changing environment variables.

## Request contract

`POST /api/try-on` as multipart form data:

- `person_image`: JPG, PNG, or WEBP (max 12 MB)
- `garment_image`: JPG, PNG, or WEBP (max 12 MB)
- `category`: `tops`, `bottoms`, or `one-pieces`
- `garment_photo_type`: `flat-lay` (default) or `model`

The backend uses 20 inference steps by default for a faster first preview; set `FASHN_NUM_TIMESTEPS` between 20 and 50 to trade speed for quality. Returns a PNG image. Product URL extraction is not implemented; the browser must upload a garment image.

## Security and deployment

- The API validates content type, size, decoded image format, dimensions, and category. Responses are marked `no-store`.
- Configure `DRESSSENSE_ALLOWED_ORIGINS` to the exact trusted frontend origins.
- Production mode refuses to start without `DRESSSENSE_API_KEY`; requests then require `X-API-Key`. Do **not** put that secret in a `VITE_*` browser variable. A public deployment needs a trusted server-side proxy/session or gateway that injects the key, plus rate limiting and abuse controls.
- Do not expose this inference service directly to the public internet without authentication, rate limiting, GPU cost controls, and privacy/retention review.
- Uploaded images are processed in memory by this API and are not intentionally written to disk. GPU/model libraries may have their own runtime memory behavior; verify the hosting environment's logging and crash-dump policies.

## Upstream model

See the [FASHN VTON v1.5 repository](https://github.com/fashn-AI/fashn-vton-1.5) for the model API, supported categories, GPU setup, weight download, and license details.
