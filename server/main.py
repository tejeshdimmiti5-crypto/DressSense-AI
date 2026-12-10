import hmac
import io
import os
import threading
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

MAX_UPLOAD_BYTES = 12 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
WEIGHTS_DIR = Path(os.getenv("FASHN_WEIGHTS_DIR", "./weights"))
API_KEY = os.getenv("DRESSSENSE_API_KEY", "")
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("DRESSSENSE_ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

if os.getenv("DRESSSENSE_ENV") == "production" and not API_KEY:
    raise RuntimeError("DRESSSENSE_API_KEY must be configured in production.")

app = FastAPI(title="DressSense AI Try-On API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)

_pipeline = None
_pipeline_lock = threading.Lock()
_inference_lock = threading.Lock()
NUM_TIMESTEPS = max(20, min(50, int(os.getenv('FASHN_NUM_TIMESTEPS', '20'))))


def get_pipeline():
    global _pipeline
    if _pipeline is None:
        with _pipeline_lock:
            if _pipeline is None:
                if not WEIGHTS_DIR.exists():
                    raise RuntimeError(
                        f"Model weights not found at {WEIGHTS_DIR}. "
                        "Download FASHN VTON v1.5 weights before running inference."
                    )
                from fashn_vton import TryOnPipeline

                _pipeline = TryOnPipeline(weights_dir=str(WEIGHTS_DIR))
    return _pipeline


async def read_image(upload: UploadFile, label: str) -> Image.Image:
    if upload.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=415, detail=f"{label} must be a JPG, PNG, or WEBP image.")
    data = await upload.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"{label} must be 12 MB or smaller.")
    if not data:
        raise HTTPException(status_code=400, detail=f"{label} is empty.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.width * probe.height > MAX_IMAGE_PIXELS:
                raise HTTPException(status_code=413, detail=f"{label} dimensions are too large.")
            probe.verify()
        image = Image.open(io.BytesIO(data)).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(status_code=400, detail=f"{label} is not a valid image.") from None
    return image


def run_inference(person: Image.Image, garment: Image.Image, category: str, garment_photo_type: str):
    # Serialize GPU work to avoid concurrent requests exhausting device memory.
    with _inference_lock:
        return get_pipeline()(
            person_image=person,
            garment_image=garment,
            category=category,
            garment_photo_type=garment_photo_type,
            num_timesteps=NUM_TIMESTEPS,
            num_samples=1,
        )


def authorize(api_key: str | None):
    if API_KEY and (not api_key or not hmac.compare_digest(api_key, API_KEY)):
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": _pipeline is not None, "weights_directory_exists": WEIGHTS_DIR.exists()}


@app.post("/api/try-on")
async def try_on(
    person_image: UploadFile = File(...),
    garment_image: UploadFile = File(...),
    category: str = Form("tops"),
    garment_photo_type: str = Form("flat-lay"),
    x_api_key: str | None = Header(default=None),
):
    authorize(x_api_key)
    if category not in {"tops", "bottoms", "one-pieces"}:
        raise HTTPException(status_code=422, detail="category must be tops, bottoms, or one-pieces.")
    if garment_photo_type not in {"model", "flat-lay"}:
        raise HTTPException(status_code=422, detail="garment_photo_type must be model or flat-lay.")

    person = await read_image(person_image, "Person photo")
    garment = await read_image(garment_image, "Garment photo")
    try:
        result = await run_in_threadpool(run_inference, person, garment, category, garment_photo_type)
        output = io.BytesIO()
        result.images[0].save(output, format="PNG")
    except Exception:
        # Do not expose local paths, model internals, or uploaded image data to clients.
        raise HTTPException(status_code=503, detail="Try-on inference failed. Check model weights and GPU service logs.") from None

    return Response(
        content=output.getvalue(),
        media_type="image/png",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
