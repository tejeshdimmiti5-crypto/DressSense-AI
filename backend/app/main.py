from __future__ import annotations
import os, sqlite3, uuid, base64, json, io
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlparse
from typing import Literal
import jwt
import psycopg
from pwdlib import PasswordHash
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.security import OAuth2PasswordBearer
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
import httpx
from PIL import Image
from pydantic import BaseModel, Field

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_PATH = Path(os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parents[1] / "dresssense.db")))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(Path(__file__).resolve().parents[1] / "uploads")))
JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_ALGORITHM = "HS256"
TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "720"))
password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)
app = FastAPI(title="DressSense AI API", version="1.1.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if x.strip()]
origins = [origin if origin.startswith(("http://", "https://")) else f"https://{origin}" for origin in origins]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def object_storage_configured() -> bool:
    required = ("S3_ENDPOINT_URL", "S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY")
    present = [bool(os.getenv(key, "").strip()) for key in required]
    if any(present) and not all(present):
        raise RuntimeError("S3 object storage is partially configured; set all four required S3_* values.")
    return all(present)


def object_storage_client():
    import boto3
    from botocore.config import Config
    return boto3.client(
        "s3",
        endpoint_url=os.environ["S3_ENDPOINT_URL"].strip(),
        aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"].strip(),
        aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"].strip(),
        region_name=os.getenv("S3_REGION", "auto"),
        config=Config(s3={"addressing_style": "path"}, retries={"max_attempts": 3}),
    )


def store_upload(filename: str, data: bytes, content_type: str) -> None:
    if object_storage_configured():
        object_storage_client().put_object(
            Bucket=os.environ["S3_BUCKET"].strip(),
            Key=f"uploads/{filename}",
            Body=data,
            ContentType=content_type,
        )
        return
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOAD_DIR / filename).write_bytes(data)


def read_upload(filename: str) -> bytes:
    if object_storage_configured():
        result = object_storage_client().get_object(
            Bucket=os.environ["S3_BUCKET"].strip(),
            Key=f"uploads/{filename}",
        )
        return result["Body"].read()
    path = UPLOAD_DIR / filename
    if not path.is_file():
        raise HTTPException(404, "Image file missing")
    return path.read_bytes()


def remove_upload(filename: str) -> None:
    try:
        if object_storage_configured():
            object_storage_client().delete_object(
                Bucket=os.environ["S3_BUCKET"].strip(),
                Key=f"uploads/{filename}",
            )
        else:
            (UPLOAD_DIR / filename).unlink(missing_ok=True)
    except Exception:
        # A failed cleanup must not hide the original database/provider error.
        pass


def image_content_type(filename: str) -> str:
    return {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(
        Path(filename).suffix.lower(), "application/octet-stream"
    )


class PostgresConnection:
    """Small DB-API adapter so existing parameterized queries work on SQLite and Postgres."""
    is_postgres = True

    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, params=()):
        return self.connection.execute(sql.replace("?", "%s"), params)

    def commit(self):
        self.connection.commit()

    def close(self):
        self.connection.close()


@contextmanager
def db():
    if DATABASE_URL:
        import psycopg
        from psycopg.rows import dict_row
        connection = psycopg.connect(DATABASE_URL, connect_timeout=10, row_factory=dict_row)
        con = PostgresConnection(connection)
    else:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(DB_PATH, timeout=15)
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("PRAGMA busy_timeout = 15000")
        con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()


def init_db():
    with db() as con:
        if getattr(con, "is_postgres", False):
            con.execute("""CREATE TABLE IF NOT EXISTS users(
                id BIGSERIAL PRIMARY KEY, email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS wardrobe(
                id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
                color TEXT NOT NULL, season TEXT NOT NULL DEFAULT 'all-season',
                occasion TEXT NOT NULL DEFAULT 'casual', image_url TEXT DEFAULT '',
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                user_id BIGINT REFERENCES users(id))""")
            con.execute("""CREATE TABLE IF NOT EXISTS tryon_jobs(
                request_id TEXT PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id),
                status_url TEXT NOT NULL, response_url TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'IN_QUEUE',
                result_json TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS user_uploads(
                filename TEXT PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id),
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("CREATE INDEX IF NOT EXISTS idx_wardrobe_user_id ON wardrobe(user_id)")
            con.execute("CREATE INDEX IF NOT EXISTS idx_tryon_user_created ON tryon_jobs(user_id, created_at)")
            con.execute("CREATE INDEX IF NOT EXISTS idx_uploads_user_id ON user_uploads(user_id)")
        else:
            con.execute("""CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS wardrobe(
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL,
                color TEXT NOT NULL, season TEXT NOT NULL DEFAULT 'all-season',
                occasion TEXT NOT NULL DEFAULT 'casual', image_url TEXT DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, user_id INTEGER REFERENCES users(id))""")
            columns = {r["name"] for r in con.execute("PRAGMA table_info(wardrobe)")}
            if "user_id" not in columns:
                con.execute("ALTER TABLE wardrobe ADD COLUMN user_id INTEGER REFERENCES users(id)")
            con.execute("""CREATE TABLE IF NOT EXISTS tryon_jobs(
                request_id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                status_url TEXT NOT NULL, response_url TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'IN_QUEUE',
                result_json TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS user_uploads(
                filename TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        con.commit()
init_db()

class RegisterIn(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=128)
class LoginIn(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)
class WardrobeIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    category: Literal["top","bottom","dress","shoes","outerwear","accessory"]
    color: str = Field(min_length=1, max_length=40)
    season: str = Field(default="all-season", min_length=1, max_length=30)
    occasion: str = Field(default="casual", min_length=1, max_length=40)
    image_url: str = Field(default="", max_length=100)
class WardrobePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    category: Literal["top","bottom","dress","shoes","outerwear","accessory"] | None = None
    color: str | None = Field(default=None, min_length=1, max_length=40)
    season: str | None = Field(default=None, min_length=1, max_length=30)
    occasion: str | None = Field(default=None, min_length=1, max_length=40)
    image_url: str | None = Field(default=None, max_length=100)
class RecommendationIn(BaseModel):
    occasion: str = Field(default="casual", min_length=1, max_length=40)
    style: str = Field(default="minimal", min_length=1, max_length=40)
    weather: str = Field(default="mild", min_length=1, max_length=30)
    preferred_colors: list[str] = Field(default_factory=list)
    wardrobe: list[WardrobeIn] = Field(default_factory=list)
class ImageAnalysisIn(BaseModel):
    image: str = Field(min_length=1, max_length=100)
    purpose: Literal["identify", "styling"] = "identify"

class ColorIn(BaseModel):
    base_color: str = Field(min_length=1, max_length=40)
    occasion: str = Field(default="everyday", min_length=1, max_length=40)
class TryOnIn(BaseModel):
    person_image: str = Field(min_length=1, max_length=100)
    garment_image: str = Field(min_length=1, max_length=100)
    category: Literal["tops", "bottoms", "one-pieces", "auto"] = "auto"

def issue_token(user_id:int):
    if not JWT_SECRET: raise HTTPException(503, "Authentication is not configured: set JWT_SECRET")
    import datetime
    now=datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode({"sub":str(user_id),"iat":now,"exp":now+datetime.timedelta(minutes=TOKEN_MINUTES)},JWT_SECRET,algorithm=JWT_ALGORITHM)

def current_user(token:str|None=Depends(oauth2_scheme)):
    if not token: raise HTTPException(401,"Sign in required",headers={"WWW-Authenticate":"Bearer"})
    if not JWT_SECRET: raise HTTPException(503,"Authentication is not configured")
    try:
        payload=jwt.decode(token,JWT_SECRET,algorithms=[JWT_ALGORITHM])
        user_id=int(payload["sub"])
    except (jwt.InvalidTokenError,KeyError,ValueError):
        raise HTTPException(401,"Invalid or expired session",headers={"WWW-Authenticate":"Bearer"})
    with db() as con: user=con.execute("SELECT id,email FROM users WHERE id=?",(user_id,)).fetchone()
    if not user: raise HTTPException(401,"Account no longer exists")
    return dict(user)

def validate_owned_image(filename: str | None, user_id: int):
    if not filename:
        return
    # Wardrobe records store only server-generated upload filenames, never arbitrary paths.
    if Path(filename).name != filename or filename in {".", ".."}:
        raise HTTPException(422, "Choose an image uploaded to your account")
    with db() as con:
        owned = con.execute(
            "SELECT 1 FROM user_uploads WHERE filename=? AND user_id=?",
            (filename, user_id),
        ).fetchone()
    if not owned:
        raise HTTPException(422, "Choose an image uploaded to your account")


def cleanup_unreferenced_upload(filename: str | None, user_id: int) -> None:
    """Remove an account-owned upload once no wardrobe item references it."""
    if not filename:
        return
    with db() as con:
        referenced = con.execute(
            "SELECT 1 FROM wardrobe WHERE user_id=? AND image_url=? LIMIT 1",
            (user_id, filename),
        ).fetchone()
        if referenced:
            return
        cur = con.execute(
            "DELETE FROM user_uploads WHERE user_id=? AND filename=?",
            (user_id, filename),
        )
        con.commit()
    if cur.rowcount:
        remove_upload(filename)


@app.get("/health")
def health(): return {"status":"ok","service":"dresssense-api","version":"1.1.0","auth_configured":bool(JWT_SECRET),"database":"postgres" if DATABASE_URL else "sqlite","object_storage_configured":object_storage_configured(),"try_on_configured":bool(os.getenv("FAL_KEY")), "gemini_configured":bool(os.getenv("GEMINI_API_KEY", "").strip())}

@app.post("/api/auth/register",status_code=201)
def register(data:RegisterIn):
    if not JWT_SECRET: raise HTTPException(503, "Authentication is not configured: set JWT_SECRET")
    email=data.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@",1)[-1]: raise HTTPException(422,"Enter a valid email address")
    with db() as con:
        try:
            cur=con.execute("INSERT INTO users(email,password_hash) VALUES(?,?) RETURNING id",(email,password_hash.hash(data.password)))
            user_id = cur.fetchone()["id"]
            con.commit()
        except (sqlite3.IntegrityError, psycopg.errors.UniqueViolation): raise HTTPException(409,"An account with this email already exists")
    return {"access_token":issue_token(user_id),"token_type":"bearer","email":email}

@app.post("/api/auth/login")
def login(data:LoginIn):
    with db() as con: user=con.execute("SELECT * FROM users WHERE email=?",(data.email.strip().lower(),)).fetchone()
    if not user or not password_hash.verify(data.password,user["password_hash"]): raise HTTPException(401,"Incorrect email or password")
    return {"access_token":issue_token(user["id"]),"token_type":"bearer","email":user["email"]}

@app.get("/api/auth/me")
def me(user=Depends(current_user)): return user

@app.get("/api/wardrobe")
def list_wardrobe(user=Depends(current_user)):
    with db() as con: rows=con.execute("SELECT * FROM wardrobe WHERE user_id=? ORDER BY id DESC",(user["id"],)).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/wardrobe", status_code=201)
def add_wardrobe(item:WardrobeIn,user=Depends(current_user)):
    validate_owned_image(item.image_url, user["id"])
    with db() as con:
        cur=con.execute("INSERT INTO wardrobe(name,category,color,season,occasion,image_url,user_id) VALUES(?,?,?,?,?,?,?) RETURNING id",
          (item.name,item.category,item.color,item.season,item.occasion,item.image_url,user["id"]))
        item_id = cur.fetchone()["id"]
        con.commit()
        row=con.execute("SELECT * FROM wardrobe WHERE id=? AND user_id=?",(item_id,user["id"])).fetchone()
    return dict(row)

@app.patch("/api/wardrobe/{item_id}")
def update_wardrobe(item_id:int,patch:WardrobePatch,user=Depends(current_user)):
    values=patch.model_dump(exclude_unset=True)
    for field in ("name", "category", "color", "season", "occasion"):
        if field in values and values[field] is None:
            raise HTTPException(422, f"{field} cannot be null")
    if not values: raise HTTPException(400,"No fields supplied")
    if "image_url" in values:
        validate_owned_image(values["image_url"], user["id"])
    with db() as con:
        existing = con.execute(
            "SELECT image_url FROM wardrobe WHERE id=? AND user_id=?",
            (item_id, user["id"]),
        ).fetchone()
        if not existing:
            raise HTTPException(404, "Item not found")
        old_image = existing["image_url"]
        assignments = ", ".join(f"{k}=?" for k in values)
        con.execute(
            f"UPDATE wardrobe SET {assignments} WHERE id=? AND user_id=?",
            (*values.values(), item_id, user["id"]),
        )
        con.commit()
        updated = dict(con.execute(
            "SELECT * FROM wardrobe WHERE id=? AND user_id=?",
            (item_id, user["id"]),
        ).fetchone())
    if "image_url" in values and values["image_url"] != old_image:
        cleanup_unreferenced_upload(old_image, user["id"])
    return updated

@app.delete("/api/wardrobe/{item_id}",status_code=204)
def delete_wardrobe(item_id:int,user=Depends(current_user)):
    with db() as con:
        existing = con.execute(
            "SELECT image_url FROM wardrobe WHERE id=? AND user_id=?",
            (item_id, user["id"]),
        ).fetchone()
        if not existing:
            raise HTTPException(404, "Item not found")
        cur = con.execute(
            "DELETE FROM wardrobe WHERE id=? AND user_id=?",
            (item_id, user["id"]),
        )
        con.commit()
    if cur.rowcount:
        cleanup_unreferenced_upload(existing["image_url"], user["id"])

MAX_IMAGE_PIXELS = 40_000_000


def decodes_as_image(data: bytes) -> bool:
    """A matching file signature is not enough: make sure the pixels can be read."""
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                return False
            image.load()
    except Exception:
        return False
    return True


def trusted_result_host(hostname: str | None) -> bool:
    """FASHN results are served from fal.ai media hosts or from FASHN's CDN."""
    return bool(hostname) and (hostname in {"fal.media", "cdn.fashn.ai"} or hostname.endswith(".fal.media"))


@app.post("/api/uploads",status_code=201)
async def upload_image(file:UploadFile=File(...),user=Depends(current_user)):
    allowed={"image/jpeg":".jpg","image/png":".png","image/webp":".webp"}
    if file.content_type not in allowed: raise HTTPException(415,"Only JPEG, PNG and WebP images are accepted")
    data=await file.read(8*1024*1024+1)
    if len(data)>8*1024*1024: raise HTTPException(413,"Image must be 8 MB or smaller")
    signatures={"image/jpeg":data.startswith(b"\xff\xd8\xff"),"image/png":data.startswith(b"\x89PNG\r\n\x1a\n"),"image/webp":len(data)>12 and data[:4]==b"RIFF" and data[8:12]==b"WEBP"}
    if not signatures[file.content_type]: raise HTTPException(415,"File contents do not match the declared image type")
    if not decodes_as_image(data): raise HTTPException(415,"The image is damaged or too large to process")
    filename=f"{uuid.uuid4().hex}{allowed[file.content_type]}"
    store_upload(filename, data, file.content_type)
    try:
        with db() as con:
            con.execute("INSERT INTO user_uploads(filename,user_id) VALUES(?,?)",(filename,user["id"]))
            con.commit()
    except Exception:
        remove_upload(filename)
        raise
    return {"filename":filename,"url":f"/api/uploads/{filename}"}

@app.get("/api/uploads/{filename}")
def get_upload(filename:str,user=Depends(current_user)):
    with db() as con: owned=con.execute("SELECT filename FROM user_uploads WHERE filename=? AND user_id=?",(filename,user["id"])).fetchone()
    if not owned: raise HTTPException(404,"Image not found")
    try:
        data = read_upload(filename)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, "Image storage is temporarily unavailable") from exc
    return Response(content=data, media_type=image_content_type(filename), headers={"Cache-Control":"private, no-store"})

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

def gemini_generate(prompt: str, image_bytes: bytes | None = None, image_mime: str | None = None) -> str:
    """Call Gemini from the server; the API key is never sent to the browser."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise HTTPException(503, "Gemini is not configured. Add GEMINI_API_KEY to the backend environment.")
    parts = [{"text": prompt}]
    if image_bytes is not None:
        if image_mime not in {"image/jpeg", "image/png", "image/webp"}:
            raise HTTPException(415, "Unsupported image type for Gemini analysis")
        parts.append({"inline_data": {"mime_type": image_mime, "data": base64.b64encode(image_bytes).decode("ascii")}})
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    try:
        response = httpx.post(
            url,
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            json={"contents": [{"role": "user", "parts": parts}],
                  "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}},
            timeout=45,
        )
        response.raise_for_status()
        payload = response.json()
        text_value = payload["candidates"][0]["content"]["parts"][0]["text"]
        if not isinstance(text_value, str) or not text_value.strip():
            raise ValueError("Empty Gemini response")
        return text_value.strip()
    except HTTPException:
        raise
    except httpx.TimeoutException as exc:
        raise HTTPException(504, "Gemini took too long to respond. Please try again.") from exc
    except httpx.HTTPStatusError as exc:
        # Do not expose provider response bodies or API credentials to clients.
        status = exc.response.status_code
        if status in (401, 403):
            raise HTTPException(502, "Gemini rejected the server API key. Check GEMINI_API_KEY and its API access.") from exc
        if status == 429:
            raise HTTPException(429, "Gemini quota or rate limit reached. Try again later.") from exc
        raise HTTPException(502, "Gemini could not process this request.") from exc
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise HTTPException(502, "Gemini returned an invalid response. Please try again.") from exc


def parse_gemini_json(raw: str) -> dict:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(502, "Gemini returned an invalid structured response.") from exc
    if not isinstance(value, dict):
        raise HTTPException(502, "Gemini returned an invalid structured response.")
    return value


@app.post("/api/analyze-image")
def analyze_image(data: ImageAnalysisIn, user=Depends(current_user)):
    image_bytes = owned_upload(data.image, user["id"])
    mime = image_content_type(data.image)
    purpose = data.purpose
    prompt = (
        "Analyze this clothing/fashion image. Return JSON only with keys: "
        "item_type (string), colors (array of strings), pattern (string), "
        "style (string), occasion_suggestions (array of strings), season (string), "
        "description (string), styling_tips (array of strings). "
        "Be concise, describe only visible attributes, and do not infer identity or sensitive traits."
        if purpose == "identify" else
        "Analyze this fashion image for styling. Return JSON only with keys: "
        "item_type (string), colors (array of strings), style (string), "
        "occasion_suggestions (array of strings), season (string), "
        "styling_tips (array of strings), complementary_colors (array of strings). "
        "Base all observations on visible clothing only."
    )
    result = parse_gemini_json(gemini_generate(prompt, image_bytes, mime))
    return {"analysis": result, "provider": "Google Gemini", "model": GEMINI_MODEL}


@app.post("/api/recommendations")
def recommendations(data:RecommendationIn):
    items=data.wardrobe
    if not items:
        raise HTTPException(422, "Add wardrobe items before generating an outfit")
    categories={item.category for item in items}
    if "dress" not in categories and not {"top", "bottom"}.issubset(categories):
        raise HTTPException(422, "Add a dress, or add both a top and bottom, before generating an outfit")
    if "shoes" not in categories:
        raise HTTPException(422, "Add shoes to your wardrobe before generating a complete outfit")
    weather=data.weather.strip().lower()
    occasion=data.occasion.strip().lower()
    style=data.style.strip().lower()
    colors=[color.strip().lower() for color in data.preferred_colors if color.strip()]
    if not colors and items:
        counts={color:sum(1 for item in items if item.color.strip().lower()==color) for color in {item.color.strip().lower() for item in items}}
        colors=[max(counts,key=counts.get)]
    anchor=colors[0] if colors else "navy"
    palette=PALETTES.get(anchor,[])

    style_terms={
        "minimal":("minimal","plain","solid","basic","neutral","simple"),
        "smart casual":("shirt","trouser","blazer","loafer","chino","tailored"),
        "streetwear":("hoodie","sneaker","oversized","graphic","cargo","denim"),
        "classic":("classic","coat","shirt","trouser","leather","navy","black","white"),
        "bohemian":("floral","linen","flowy","embroidered","earth","relaxed"),
        "quiet luxury":("linen","cashmere","wool","tailored","neutral","cream","beige","camel"),
    }
    weather_seasons={
        "warm":{"summer","all-season"},
        "hot":{"summer","all-season"},
        "cool":{"winter","all-season"},
        "cold":{"winter","all-season"},
        "rainy":{"monsoon","winter","all-season"},
        "mild":{"all-season","spring","autumn"},
    }
    preferred_seasons=weather_seasons.get(weather,{"all-season"})

    def score(item):
        value=0
        item_occasion=item.occasion.strip().lower()
        if item_occasion==occasion:
            value+=5
        elif item_occasion in {"casual","everyday","all"}:
            value+=1
        item_season=item.season.strip().lower()
        if item_season in preferred_seasons:
            value+=3 if item_season!="all-season" else 2
        item_color=item.color.strip().lower()
        if item_color in colors:
            value+=5
        elif item_color in palette:
            value+=2
        searchable=f"{item.name} {item.color} {item.category}".lower()
        if any(term in searchable for term in style_terms.get(style,())):
            value+=2
        return value

    by={category:sorted((item for item in items if item.category==category),key=score,reverse=True)
        for category in ("top","bottom","dress","shoes","outerwear","accessory")}
    if by["dress"]:
        pieces=[by["dress"][0].name]
    else:
        pieces=[by["top"][0].name, by["bottom"][0].name]
    pieces.append(by["shoes"][0].name)
    if weather in ("cold","cool","rainy") and by["outerwear"]:
        pieces.append(by["outerwear"][0].name)
    if by["accessory"]:
        pieces.append(by["accessory"][0].name)
    return {"title":f"{data.style.title()} {data.occasion.title()} Look","occasion":data.occasion,
            "style":data.style,"weather":data.weather,"pieces":pieces,
            "styling_tip":f"Build around {anchor}; balance proportions, season and occasion with complementary colours.",
            "disclaimer":"Rule-based styling recommendation. This is not an AI-generated virtual try-on."}

PALETTES={"black":["white","cream","camel","silver","burgundy"],"white":["navy","denim","olive","black","tan"],"blue":["white","beige","grey","brown","cream"],"navy":["white","camel","light blue","burgundy","grey"],"red":["black","white","denim","cream","navy"],"green":["cream","brown","black","white","tan"],"beige":["white","brown","olive","navy","black"],"pink":["white","grey","navy","cream","denim"],"brown":["cream","blue","white","olive","black"],"grey":["black","white","navy","pink","burgundy"]}
@app.post("/api/color-match")
def color_match(data:ColorIn):
    return {"base_color":data.base_color,"occasion":data.occasion,"matches":PALETTES.get(data.base_color.strip().lower(),["white","black","navy","beige","grey"]),"tip":"Use one dominant colour, one supporting neutral, and a small accent."}

FAL_MODEL="fal-ai/fashn/tryon/v1.6"
FAL_QUEUE="https://queue.fal.run"
def owned_upload(filename:str,user_id:int) -> bytes:
    if Path(filename).name != filename or filename in {"", ".", ".."}:
        raise HTTPException(404, "Uploaded image not found")
    with db() as con:
        row=con.execute("SELECT filename FROM user_uploads WHERE filename=? AND user_id=?",(filename,user_id)).fetchone()
    if not row:
        raise HTTPException(404,"Uploaded image not found")
    try:
        return read_upload(filename)
    except HTTPException:
        raise HTTPException(404,"Uploaded image not found")
    except Exception as exc:
        raise HTTPException(502,"Image storage is temporarily unavailable") from exc

@app.get("/api/try-on/status")
def try_on_status(user=Depends(current_user)):
    configured=bool(os.getenv("FAL_KEY", "").strip())
    return {"available":configured,"provider":"fal.ai FASHN v1.6" if configured else None,"model":FAL_MODEL,"message":"Virtual try-on is ready to submit paid inference jobs." if configured else "Set FAL_KEY on the backend to enable real virtual try-on. Never put this key in the frontend."}

@app.post("/api/try-on",status_code=202)
async def submit_try_on(payload:TryOnIn,user=Depends(current_user)):
    key=os.getenv("FAL_KEY", "").strip()
    if not key: raise HTTPException(503,"Virtual try-on is not configured. Add FAL_KEY to the backend environment.")
    daily_limit=max(1,int(os.getenv("TRYON_DAILY_LIMIT","5")))
    reservation_id=f"pending-{uuid.uuid4().hex}"
    # Reserve quota under a write lock so parallel requests cannot exceed the paid-call limit.
    with db() as con:
        if getattr(con, "is_postgres", False):
            con.execute("SELECT pg_advisory_xact_lock(?)", (user["id"],))
            used=con.execute("SELECT COUNT(*) AS n FROM tryon_jobs WHERE user_id=? AND created_at::date=CURRENT_DATE",(user["id"],)).fetchone()["n"]
        else:
            con.execute("BEGIN IMMEDIATE")
            used=con.execute("SELECT COUNT(*) AS n FROM tryon_jobs WHERE user_id=? AND date(created_at)=date('now')",(user["id"],)).fetchone()["n"]
        if used>=daily_limit: raise HTTPException(429,f"Daily virtual try-on limit reached ({daily_limit} per day)")
        con.execute(
            "INSERT INTO tryon_jobs(request_id,user_id,status_url,response_url,status) VALUES(?,?,?,?,?)",
            (reservation_id,user["id"],f"{FAL_QUEUE}/pending",f"{FAL_QUEUE}/pending","SUBMITTING"),
        )
        con.commit()
    try:
        person_bytes=owned_upload(payload.person_image,user["id"])
        garment_bytes=owned_upload(payload.garment_image,user["id"])
        def data_uri(filename:str, image_bytes:bytes):
            mime=image_content_type(filename)
            if mime not in {"image/jpeg","image/png","image/webp"}:
                raise HTTPException(415,"Unsupported stored image type")
            return f"data:{mime};base64,"+base64.b64encode(image_bytes).decode("ascii")
        body={"model_image":data_uri(payload.person_image,person_bytes),"garment_image":data_uri(payload.garment_image,garment_bytes),"category":payload.category,"mode":"balanced","num_samples":1,"enable_safety_checker":True}
        async with httpx.AsyncClient(timeout=45) as client:
            response=await client.post(f"{FAL_QUEUE}/{FAL_MODEL}",headers={"Authorization":f"Key {key}","Content-Type":"application/json"},json=body)
        if response.status_code>=400: raise HTTPException(502,f"Try-on provider rejected the request ({response.status_code})")
        try:
            data=response.json()
        except ValueError as exc:
            raise HTTPException(502,"Provider returned an invalid queue response") from exc
        if not isinstance(data,dict): raise HTTPException(502,"Provider returned an invalid queue response")
        request_id=data.get("request_id"); status_url=data.get("status_url"); response_url=data.get("response_url")
        if not all(isinstance(v,str) and v for v in (request_id,status_url,response_url)):
            raise HTTPException(502,"Provider returned an invalid queue response")
        if any(urlparse(v).scheme!="https" or urlparse(v).hostname!="queue.fal.run" for v in (status_url,response_url)):
            raise HTTPException(502,"Provider returned an unexpected queue URL")
        with db() as con:
            cur=con.execute(
                "UPDATE tryon_jobs SET request_id=?,status_url=?,response_url=?,status='IN_QUEUE' WHERE request_id=? AND user_id=?",
                (request_id,status_url,response_url,reservation_id,user["id"]),
            )
            con.commit()
            if not cur.rowcount: raise HTTPException(500,"Could not save the try-on request")
        return {"request_id":request_id,"status":"IN_QUEUE","message":"Your try-on is queued."}
    except httpx.HTTPError as exc:
        timed_out=isinstance(exc,httpx.TimeoutException)
        with db() as con:
            con.execute("DELETE FROM tryon_jobs WHERE request_id=? AND user_id=?",(reservation_id,user["id"]))
            con.commit()
        if timed_out: raise HTTPException(504,"The try-on provider took too long to respond. Please try again.") from exc
        raise HTTPException(502,"Could not reach the virtual try-on provider") from exc
    except Exception:
        with db() as con:
            con.execute("DELETE FROM tryon_jobs WHERE request_id=? AND user_id=?",(reservation_id,user["id"]))
            con.commit()
        raise

TRYON_FAILED="The model could not generate this try-on. Use a clear, front-facing photo of one person and a single garment."


def fail_job(request_id:str):
    with db() as con:
        con.execute("UPDATE tryon_jobs SET status='FAILED' WHERE request_id=?",(request_id,))
        con.commit()
    return {"request_id":request_id,"status":"FAILED","images":[],"error":TRYON_FAILED}


@app.get("/api/try-on/{request_id}")
async def get_try_on(request_id:str,user=Depends(current_user)):
    with db() as con: job=con.execute("SELECT * FROM tryon_jobs WHERE request_id=? AND user_id=?",(request_id,user["id"])).fetchone()
    if not job: raise HTTPException(404,"Try-on request not found")
    if job["status"]=="COMPLETED" and job["result_json"]:
        return {"request_id":request_id,"status":"COMPLETED","images":json.loads(job["result_json"])}
    if job["status"]=="FAILED":
        return {"request_id":request_id,"status":"FAILED","images":[],"error":TRYON_FAILED}
    key=os.getenv("FAL_KEY","").strip()
    if not key: raise HTTPException(503,"FAL_KEY is not configured")
    headers={"Authorization":f"Key {key}"}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            status_response=await client.get(job["status_url"],headers=headers)
            if status_response.status_code>=400: raise HTTPException(502,"Could not read try-on job status")
            try:
                status_data=status_response.json()
            except ValueError as exc:
                raise HTTPException(502,"Provider returned an invalid job status") from exc
            if not isinstance(status_data,dict):
                raise HTTPException(502,"Provider returned an invalid job status")
            status=status_data.get("status","UNKNOWN")
            if not isinstance(status,str):
                status="UNKNOWN"
            result_data=None
            if status=="FAILED" or (status=="COMPLETED" and status_data.get("error")):
                return fail_job(request_id)
            if status=="COMPLETED":
                result_response=await client.get(job["response_url"],headers=headers)
                # A 4xx here means the model rejected the job, so polling again cannot help.
                if 400<=result_response.status_code<500 and result_response.status_code not in (401,403,408,429):
                    return fail_job(request_id)
                if result_response.status_code>=400: raise HTTPException(502,"Try-on completed but result retrieval failed")
                try:
                    result_data=result_response.json()
                except ValueError as exc:
                    raise HTTPException(502,"Provider returned an invalid try-on result") from exc
                if not isinstance(result_data,dict):
                    raise HTTPException(502,"Provider returned an invalid try-on result")
    except httpx.TimeoutException: raise HTTPException(504,"The try-on provider took too long to respond")
    except httpx.HTTPError: raise HTTPException(502,"Could not reach the virtual try-on provider")
    images=[]
    if result_data:
        for image in result_data.get("images",[]):
            if not isinstance(image,dict):
                continue
            image_url=image.get("url")
            if not image_url: continue
            parsed=urlparse(image_url)
            if parsed.scheme!="https" or not trusted_result_host(parsed.hostname): continue
            try:
                chunks=[];total=0;too_large=False
                async with httpx.AsyncClient(timeout=60,follow_redirects=False) as client:
                    async with client.stream("GET",image_url) as media:
                        mime=media.headers.get("content-type","").split(";")[0]
                        if media.status_code!=200 or mime not in ("image/png","image/jpeg","image/webp"): continue
                        declared=media.headers.get("content-length")
                        if declared and int(declared)>12*1024*1024: continue
                        async for chunk in media.aiter_bytes():
                            total+=len(chunk)
                            if total>12*1024*1024:
                                too_large=True;break
                            chunks.append(chunk)
                if too_large: continue
                image_bytes=b"".join(chunks)
            except (httpx.HTTPError,ValueError): continue
            signatures={"image/jpeg":image_bytes.startswith(b"\xff\xd8\xff"),"image/png":image_bytes.startswith(b"\x89PNG\r\n\x1a\n"),"image/webp":len(image_bytes)>12 and image_bytes[:4]==b"RIFF" and image_bytes[8:12]==b"WEBP"}
            if not signatures[mime]: continue
            ext={"image/png":".png","image/jpeg":".jpg","image/webp":".webp"}[mime]
            filename=f"{uuid.uuid4().hex}{ext}"
            store_upload(filename, image_bytes, mime)
            try:
                with db() as con:
                    con.execute("INSERT INTO user_uploads(filename,user_id) VALUES(?,?)",(filename,user["id"]))
                    con.commit()
            except Exception:
                remove_upload(filename)
                raise
            images.append({"filename":filename,"url":f"/api/uploads/{filename}"})
        if not images: raise HTTPException(502,"Provider completed without a usable image result")
    with db() as con: con.execute("UPDATE tryon_jobs SET status=?,result_json=? WHERE request_id=?",(status,json.dumps(images) if images else None,request_id));con.commit()
    return {"request_id":request_id,"status":status,"queue_position":status_data.get("queue_position"),"images":images,"error":status_data.get("error")}    categories={item.category for item in items}
    if "dress" not in categories and not {"top", "bottom"}.issubset(categories):
        raise HTTPException(422, "Add a dress, or add both a top and bottom, before generating an outfit")
    if "shoes" not in categories:
        raise HTTPException(422, "Add shoes to your wardrobe before generating a complete outfit")
    weather=data.weather.strip().lower()
    occasion=data.occasion.strip().lower()
    style=data.style.strip().lower()
    colors=[color.strip().lower() for color in data.preferred_colors if color.strip()]
    if not colors and items:
        counts={color:sum(1 for item in items if item.color.strip().lower()==color) for color in {item.color.strip().lower() for item in items}}
        colors=[max(counts,key=counts.get)]
    anchor=colors[0] if colors else "navy"
    palette=PALETTES.get(anchor,[])

    style_terms={
        "minimal":("minimal","plain","solid","basic","neutral","simple"),
        "smart casual":("shirt","trouser","blazer","loafer","chino","tailored"),
        "streetwear":("hoodie","sneaker","oversized","graphic","cargo","denim"),
        "classic":("classic","coat","shirt","trouser","leather","navy","black","white"),
        "bohemian":("floral","linen","flowy","embroidered","earth","relaxed"),
        "quiet luxury":("linen","cashmere","wool","tailored","neutral","cream","beige","camel"),
    }
    weather_seasons={
        "warm":{"summer","all-season"},
        "hot":{"summer","all-season"},
        "cool":{"winter","all-season"},
        "cold":{"winter","all-season"},
        "rainy":{"monsoon","winter","all-season"},
        "mild":{"all-season","spring","autumn"},
    }
    preferred_seasons=weather_seasons.get(weather,{"all-season"})

    def score(item):
        value=0
        item_occasion=item.occasion.strip().lower()
        if item_occasion==occasion:
            value+=5
        elif item_occasion in {"casual","everyday","all"}:
            value+=1
        item_season=item.season.strip().lower()
        if item_season in preferred_seasons:
            value+=3 if item_season!="all-season" else 2
        item_color=item.color.strip().lower()
        if item_color in colors:
            value+=5
        elif item_color in palette:
            value+=2
        searchable=f"{item.name} {item.color} {item.category}".lower()
        if any(term in searchable for term in style_terms.get(style,())):
            value+=2
        return value

    by={category:sorted((item for item in items if item.category==category),key=score,reverse=True)
        for category in ("top","bottom","dress","shoes","outerwear","accessory")}
    if by["dress"]:
        pieces=[by["dress"][0].name]
    else:
        pieces=[by["top"][0].name, by["bottom"][0].name]
    pieces.append(by["shoes"][0].name)
    if weather in ("cold","cool","rainy") and by["outerwear"]:
        pieces.append(by["outerwear"][0].name)
    if by["accessory"]:
        pieces.append(by["accessory"][0].name)
    return {"title":f"{data.style.title()} {data.occasion.title()} Look","occasion":data.occasion,
            "style":data.style,"weather":data.weather,"pieces":pieces,
            "styling_tip":f"Build around {anchor}; balance proportions, season and occasion with complementary colours.",
            "disclaimer":"Rule-based styling recommendation. This is not an AI-generated virtual try-on."}

PALETTES={"black":["white","cream","camel","silver","burgundy"],"white":["navy","denim","olive","black","tan"],"blue":["white","beige","grey","brown","cream"],"navy":["white","camel","light blue","burgundy","grey"],"red":["black","white","denim","cream","navy"],"green":["cream","brown","black","white","tan"],"beige":["white","brown","olive","navy","black"],"pink":["white","grey","navy","cream","denim"],"brown":["cream","blue","white","olive","black"],"grey":["black","white","navy","pink","burgundy"]}
@app.post("/api/color-match")
def color_match(data:ColorIn):
    return {"base_color":data.base_color,"occasion":data.occasion,"matches":PALETTES.get(data.base_color.strip().lower(),["white","black","navy","beige","grey"]),"tip":"Use one dominant colour, one supporting neutral, and a small accent."}

FAL_MODEL="fal-ai/fashn/tryon/v1.6"
FAL_QUEUE="https://queue.fal.run"
def owned_upload(filename:str,user_id:int) -> bytes:
    if Path(filename).name != filename or filename in {"", ".", ".."}:
        raise HTTPException(404, "Uploaded image not found")
    with db() as con:
        row=con.execute("SELECT filename FROM user_uploads WHERE filename=? AND user_id=?",(filename,user_id)).fetchone()
    if not row:
        raise HTTPException(404,"Uploaded image not found")
    try:
        return read_upload(filename)
    except HTTPException:
        raise HTTPException(404,"Uploaded image not found")
    except Exception as exc:
        raise HTTPException(502,"Image storage is temporarily unavailable") from exc

@app.get("/api/try-on/status")
def try_on_status(user=Depends(current_user)):
    configured=bool(os.getenv("FAL_KEY", "").strip())
    return {"available":configured,"provider":"fal.ai FASHN v1.6" if configured else None,"model":FAL_MODEL,"message":"Virtual try-on is ready to submit paid inference jobs." if configured else "Set FAL_KEY on the backend to enable real virtual try-on. Never put this key in the frontend."}

@app.post("/api/try-on",status_code=202)
async def submit_try_on(payload:TryOnIn,user=Depends(current_user)):
    key=os.getenv("FAL_KEY", "").strip()
    if not key: raise HTTPException(503,"Virtual try-on is not configured. Add FAL_KEY to the backend environment.")
    daily_limit=max(1,int(os.getenv("TRYON_DAILY_LIMIT","5")))
    reservation_id=f"pending-{uuid.uuid4().hex}"
    # Reserve quota under a write lock so parallel requests cannot exceed the paid-call limit.
    with db() as con:
        if getattr(con, "is_postgres", False):
            con.execute("SELECT pg_advisory_xact_lock(?)", (user["id"],))
            used=con.execute("SELECT COUNT(*) AS n FROM tryon_jobs WHERE user_id=? AND created_at::date=CURRENT_DATE",(user["id"],)).fetchone()["n"]
        else:
            con.execute("BEGIN IMMEDIATE")
            used=con.execute("SELECT COUNT(*) AS n FROM tryon_jobs WHERE user_id=? AND date(created_at)=date('now')",(user["id"],)).fetchone()["n"]
        if used>=daily_limit: raise HTTPException(429,f"Daily virtual try-on limit reached ({daily_limit} per day)")
        con.execute(
            "INSERT INTO tryon_jobs(request_id,user_id,status_url,response_url,status) VALUES(?,?,?,?,?)",
            (reservation_id,user["id"],f"{FAL_QUEUE}/pending",f"{FAL_QUEUE}/pending","SUBMITTING"),
        )
        con.commit()
    try:
        person_bytes=owned_upload(payload.person_image,user["id"])
        garment_bytes=owned_upload(payload.garment_image,user["id"])
        def data_uri(filename:str, image_bytes:bytes):
            mime=image_content_type(filename)
            if mime not in {"image/jpeg","image/png","image/webp"}:
                raise HTTPException(415,"Unsupported stored image type")
            return f"data:{mime};base64,"+base64.b64encode(image_bytes).decode("ascii")
        body={"model_image":data_uri(payload.person_image,person_bytes),"garment_image":data_uri(payload.garment_image,garment_bytes),"category":payload.category,"mode":"balanced","num_samples":1,"enable_safety_checker":True}
        async with httpx.AsyncClient(timeout=45) as client:
            response=await client.post(f"{FAL_QUEUE}/{FAL_MODEL}",headers={"Authorization":f"Key {key}","Content-Type":"application/json"},json=body)
        if response.status_code>=400: raise HTTPException(502,f"Try-on provider rejected the request ({response.status_code})")
        try:
            data=response.json()
        except ValueError as exc:
            raise HTTPException(502,"Provider returned an invalid queue response") from exc
        if not isinstance(data,dict): raise HTTPException(502,"Provider returned an invalid queue response")
        request_id=data.get("request_id"); status_url=data.get("status_url"); response_url=data.get("response_url")
        if not all(isinstance(v,str) and v for v in (request_id,status_url,response_url)):
            raise HTTPException(502,"Provider returned an invalid queue response")
        if any(urlparse(v).scheme!="https" or urlparse(v).hostname!="queue.fal.run" for v in (status_url,response_url)):
            raise HTTPException(502,"Provider returned an unexpected queue URL")
        with db() as con:
            cur=con.execute(
                "UPDATE tryon_jobs SET request_id=?,status_url=?,response_url=?,status='IN_QUEUE' WHERE request_id=? AND user_id=?",
                (request_id,status_url,response_url,reservation_id,user["id"]),
            )
            con.commit()
            if not cur.rowcount: raise HTTPException(500,"Could not save the try-on request")
        return {"request_id":request_id,"status":"IN_QUEUE","message":"Your try-on is queued."}
    except httpx.HTTPError as exc:
        timed_out=isinstance(exc,httpx.TimeoutException)
        with db() as con:
            con.execute("DELETE FROM tryon_jobs WHERE request_id=? AND user_id=?",(reservation_id,user["id"]))
            con.commit()
        if timed_out: raise HTTPException(504,"The try-on provider took too long to respond. Please try again.") from exc
        raise HTTPException(502,"Could not reach the virtual try-on provider") from exc
    except Exception:
        with db() as con:
            con.execute("DELETE FROM tryon_jobs WHERE request_id=? AND user_id=?",(reservation_id,user["id"]))
            con.commit()
        raise

TRYON_FAILED="The model could not generate this try-on. Use a clear, front-facing photo of one person and a single garment."


def fail_job(request_id:str):
    with db() as con:
        con.execute("UPDATE tryon_jobs SET status='FAILED' WHERE request_id=?",(request_id,))
        con.commit()
    return {"request_id":request_id,"status":"FAILED","images":[],"error":TRYON_FAILED}


@app.get("/api/try-on/{request_id}")
async def get_try_on(request_id:str,user=Depends(current_user)):
    with db() as con: job=con.execute("SELECT * FROM tryon_jobs WHERE request_id=? AND user_id=?",(request_id,user["id"])).fetchone()
    if not job: raise HTTPException(404,"Try-on request not found")
    if job["status"]=="COMPLETED" and job["result_json"]:
        return {"request_id":request_id,"status":"COMPLETED","images":json.loads(job["result_json"])}
    if job["status"]=="FAILED":
        return {"request_id":request_id,"status":"FAILED","images":[],"error":TRYON_FAILED}
    key=os.getenv("FAL_KEY","").strip()
    if not key: raise HTTPException(503,"FAL_KEY is not configured")
    headers={"Authorization":f"Key {key}"}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            status_response=await client.get(job["status_url"],headers=headers)
            if status_response.status_code>=400: raise HTTPException(502,"Could not read try-on job status")
            try:
                status_data=status_response.json()
            except ValueError as exc:
                raise HTTPException(502,"Provider returned an invalid job status") from exc
            if not isinstance(status_data,dict):
                raise HTTPException(502,"Provider returned an invalid job status")
            status=status_data.get("status","UNKNOWN")
            if not isinstance(status,str):
                status="UNKNOWN"
            result_data=None
            if status=="FAILED" or (status=="COMPLETED" and status_data.get("error")):
                return fail_job(request_id)
            if status=="COMPLETED":
                result_response=await client.get(job["response_url"],headers=headers)
                # A 4xx here means the model rejected the job, so polling again cannot help.
                if 400<=result_response.status_code<500 and result_response.status_code not in (401,403,408,429):
                    return fail_job(request_id)
                if result_response.status_code>=400: raise HTTPException(502,"Try-on completed but result retrieval failed")
                try:
                    result_data=result_response.json()
                except ValueError as exc:
                    raise HTTPException(502,"Provider returned an invalid try-on result") from exc
                if not isinstance(result_data,dict):
                    raise HTTPException(502,"Provider returned an invalid try-on result")
    except httpx.TimeoutException: raise HTTPException(504,"The try-on provider took too long to respond")
    except httpx.HTTPError: raise HTTPException(502,"Could not reach the virtual try-on provider")
    images=[]
    if result_data:
        for image in result_data.get("images",[]):
            if not isinstance(image,dict):
                continue
            image_url=image.get("url")
            if not image_url: continue
            parsed=urlparse(image_url)
            if parsed.scheme!="https" or not trusted_result_host(parsed.hostname): continue
            try:
                chunks=[];total=0;too_large=False
                async with httpx.AsyncClient(timeout=60,follow_redirects=False) as client:
                    async with client.stream("GET",image_url) as media:
                        mime=media.headers.get("content-type","").split(";")[0]
                        if media.status_code!=200 or mime not in ("image/png","image/jpeg","image/webp"): continue
                        declared=media.headers.get("content-length")
                        if declared and int(declared)>12*1024*1024: continue
                        async for chunk in media.aiter_bytes():
                            total+=len(chunk)
                            if total>12*1024*1024:
                                too_large=True;break
                            chunks.append(chunk)
                if too_large: continue
                image_bytes=b"".join(chunks)
            except (httpx.HTTPError,ValueError): continue
            signatures={"image/jpeg":image_bytes.startswith(b"\xff\xd8\xff"),"image/png":image_bytes.startswith(b"\x89PNG\r\n\x1a\n"),"image/webp":len(image_bytes)>12 and image_bytes[:4]==b"RIFF" and image_bytes[8:12]==b"WEBP"}
            if not signatures[mime]: continue
            ext={"image/png":".png","image/jpeg":".jpg","image/webp":".webp"}[mime]
            filename=f"{uuid.uuid4().hex}{ext}"
            store_upload(filename, image_bytes, mime)
            try:
                with db() as con:
                    con.execute("INSERT INTO user_uploads(filename,user_id) VALUES(?,?)",(filename,user["id"]))
                    con.commit()
            except Exception:
                remove_upload(filename)
                raise
            images.append({"filename":filename,"url":f"/api/uploads/{filename}"})
        if not images: raise HTTPException(502,"Provider completed without a usable image result")
    with db() as con: con.execute("UPDATE tryon_jobs SET status=?,result_json=? WHERE request_id=?",(status,json.dumps(images) if images else None,request_id));con.commit()
    return {"request_id":request_id,"status":status,"queue_position":status_data.get("queue_position"),"images":images,"error":status_data.get("error")}
