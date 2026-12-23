import io
import os
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from app import main as api

@pytest.fixture
def client(tmp_path,monkeypatch):
    test_database_url = os.getenv("TEST_DATABASE_URL", "").strip()
    monkeypatch.setattr(api, "DATABASE_URL", test_database_url)
    monkeypatch.setattr(api, "DB_PATH", tmp_path / "test.sqlite")
    monkeypatch.setattr(api, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(api, "JWT_SECRET", "test-secret-that-is-only-for-tests")
    api.init_db()
    if test_database_url:
        with api.db() as con:
            con.execute("TRUNCATE TABLE tryon_jobs, user_uploads, wardrobe, users RESTART IDENTITY CASCADE")
            con.commit()
    with TestClient(api.app) as c:
        yield c

def account(client,email="person@example.com"):
    response=client.post("/api/auth/register",json={"email":email,"password":"long-test-password"})
    assert response.status_code==201
    return {"Authorization":"Bearer "+response.json()["access_token"]}

def test_health(client):
    response=client.get("/health")
    assert response.json()["status"]=="ok"
    assert response.json()["auth_configured"] is True

def test_register_duplicate_and_login(client):
    account(client)
    assert client.post("/api/auth/register",json={"email":"person@example.com","password":"long-test-password"}).status_code==409
    assert client.post("/api/auth/login",json={"email":"person@example.com","password":"long-test-password"}).status_code==200
    assert client.post("/api/auth/login",json={"email":"person@example.com","password":"wrong-password"}).status_code==401

def test_wardrobe_requires_auth_and_crud(client):
    assert client.get("/api/wardrobe").status_code==401
    headers=account(client)
    created=client.post("/api/wardrobe",headers=headers,json={"name":"White shirt","category":"top","color":"white"})
    assert created.status_code==201
    item=created.json()
    assert client.patch(f"/api/wardrobe/{item['id']}",headers=headers,json={"color":"cream"}).json()["color"]=="cream"
    assert client.delete(f"/api/wardrobe/{item['id']}",headers=headers).status_code==204

def test_users_cannot_read_or_delete_each_others_items(client):
    first=account(client,"first@example.com")
    second=account(client,"second@example.com")
    item=client.post("/api/wardrobe",headers=first,json={"name":"Private jacket","category":"outerwear","color":"black"}).json()
    assert client.get("/api/wardrobe",headers=second).json()==[]
    assert client.delete(f"/api/wardrobe/{item['id']}",headers=second).status_code==404


def test_wardrobe_patch_rejects_null_or_invalid_required_values(client):
    headers = account(client)
    item = client.post(
        "/api/wardrobe",
        headers=headers,
        json={"name": "Everyday shirt", "category": "top", "color": "white"},
    ).json()
    assert client.patch(
        f"/api/wardrobe/{item['id']}", headers=headers, json={"color": None}
    ).status_code == 422
    assert client.patch(
        f"/api/wardrobe/{item['id']}", headers=headers, json={"color": ""}
    ).status_code == 422
    assert client.patch(
        f"/api/wardrobe/{item['id']}", headers=headers, json={"season": ""}
    ).status_code == 422


def test_login_rejects_unbounded_credentials(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": "x" * 129},
    )
    assert response.status_code == 422

def test_recommendation_requires_a_complete_real_wardrobe(client):
    empty=client.post("/api/recommendations",json={"occasion":"college","style":"smart casual","weather":"mild"})
    assert empty.status_code==422
    incomplete=client.post("/api/recommendations",json={"occasion":"college","style":"smart casual","weather":"mild","wardrobe":[{"name":"White shirt","category":"top","color":"white"}]})
    assert incomplete.status_code==422
    no_shoes=client.post("/api/recommendations",json={"occasion":"college","style":"smart casual","weather":"mild","wardrobe":[{"name":"White shirt","category":"top","color":"white"},{"name":"Blue jeans","category":"bottom","color":"blue"}]})
    assert no_shoes.status_code==422
    complete=client.post("/api/recommendations",json={"occasion":"college","style":"smart casual","weather":"mild","wardrobe":[{"name":"White shirt","category":"top","color":"white"},{"name":"Blue jeans","category":"bottom","color":"blue"},{"name":"White sneakers","category":"shoes","color":"white"}]})
    assert complete.status_code==200
    assert complete.json()["pieces"]==["White shirt","Blue jeans","White sneakers"]
    dress=client.post("/api/recommendations",json={"occasion":"party","style":"classic","weather":"mild","wardrobe":[{"name":"Black dress","category":"dress","color":"black"},{"name":"Black heels","category":"shoes","color":"black"}]})
    assert dress.status_code==200
    assert dress.json()["pieces"]==["Black dress","Black heels"]
    rainy=client.post("/api/recommendations",json={"occasion":"college","style":"minimal","weather":"rainy","wardrobe":[{"name":"White shirt","category":"top","color":"white"},{"name":"Blue jeans","category":"bottom","color":"blue"},{"name":"White sneakers","category":"shoes","color":"white"}]})
    assert rainy.status_code==200
    assert rainy.json()["pieces"]==["White shirt","Blue jeans","White sneakers"]
    assert "navy" in client.post("/api/color-match",json={"base_color":"white"}).json()["matches"]

def test_upload_and_private_image_access(client):
    owner=account(client,"owner@example.com")
    stranger=account(client,"stranger@example.com")
    png=png_bytes()
    uploaded=client.post("/api/uploads",headers=owner,files={"file":("shirt.png",png,"image/png")})
    assert uploaded.status_code==201
    filename=uploaded.json()["filename"]
    assert client.get("/api/uploads/"+filename,headers=owner).status_code==200
    assert client.get("/api/uploads/"+filename,headers=stranger).status_code==404
    assert client.post("/api/uploads",headers=owner,files={"file":("bad.txt",b"no","text/plain")}).status_code==415


def test_wardrobe_image_uploads_are_cleaned_only_after_last_reference(client):
    headers = account(client, "cleanup@example.com")
    png = png_bytes()
    upload = client.post(
        "/api/uploads",
        headers=headers,
        files={"file": ("shared.png", png, "image/png")},
    )
    assert upload.status_code == 201
    filename = upload.json()["filename"]
    first = client.post(
        "/api/wardrobe",
        headers=headers,
        json={"name": "First shirt", "category": "top", "color": "white", "image_url": filename},
    ).json()
    second = client.post(
        "/api/wardrobe",
        headers=headers,
        json={"name": "Second shirt", "category": "top", "color": "cream", "image_url": filename},
    ).json()

    assert client.delete(f"/api/wardrobe/{first['id']}", headers=headers).status_code == 204
    assert client.get(f"/api/uploads/{filename}", headers=headers).status_code == 200

    assert client.delete(f"/api/wardrobe/{second['id']}", headers=headers).status_code == 204
    assert client.get(f"/api/uploads/{filename}", headers=headers).status_code == 404
    with api.db() as con:
        assert con.execute("SELECT 1 FROM user_uploads WHERE filename=?", (filename,)).fetchone() is None


def test_replacing_wardrobe_image_cleans_old_upload(client):
    headers = account(client, "replace-image@example.com")
    png = png_bytes()
    filenames = []
    for label in ("old", "new"):
        response = client.post(
            "/api/uploads",
            headers=headers,
            files={"file": (f"{label}.png", png, "image/png")},
        )
        assert response.status_code == 201
        filenames.append(response.json()["filename"])
    item = client.post(
        "/api/wardrobe",
        headers=headers,
        json={"name": "Everyday shirt", "category": "top", "color": "white", "image_url": filenames[0]},
    ).json()

    changed = client.patch(
        f"/api/wardrobe/{item['id']}",
        headers=headers,
        json={"image_url": filenames[1]},
    )
    assert changed.status_code == 200
    assert changed.json()["image_url"] == filenames[1]
    assert client.get(f"/api/uploads/{filenames[0]}", headers=headers).status_code == 404
    assert client.get(f"/api/uploads/{filenames[1]}", headers=headers).status_code == 200


def test_upload_rejects_files_larger_than_limit(client):
    headers = account(client, "large-upload@example.com")
    oversized = b"\x89PNG\r\n\x1a\n" + b"x" * (8 * 1024 * 1024)
    response = client.post(
        "/api/uploads",
        headers=headers,
        files={"file": ("large.png", oversized, "image/png")},
    )
    assert response.status_code == 413

def test_try_on_status_explains_provider_requirement(client,monkeypatch):
    monkeypatch.delenv("FAL_KEY",raising=False)
    headers=account(client)
    result=client.get("/api/try-on/status",headers=headers).json()
    assert result["available"] is False

def test_try_on_rejects_invalid_garment_category(client,monkeypatch):
    headers=account(client)
    monkeypatch.setenv("FAL_KEY","test-key")
    response=client.post("/api/try-on",headers=headers,json={"person_image":"person.png","garment_image":"garment.png","category":"hats"})
    assert response.status_code==422

def test_try_on_submit_requires_provider_key(client,monkeypatch):
    headers=account(client)
    monkeypatch.delenv("FAL_KEY",raising=False)
    response=client.post("/api/try-on",headers=headers,json={"person_image":"person.png","garment_image":"garment.png"})
    assert response.status_code==503

def test_try_on_daily_quota_blocks_extra_paid_calls(client,monkeypatch):
    headers=account(client)
    monkeypatch.setenv("FAL_KEY","test-key")
    monkeypatch.setenv("TRYON_DAILY_LIMIT","1")
    with api.db() as con:
        con.execute("INSERT INTO tryon_jobs(request_id,user_id,status_url,response_url,status) VALUES(?,?,?,?,?)",
                    ("already-used",1,"https://queue.fal.run/status","https://queue.fal.run/result","IN_QUEUE"))
        con.commit()
    response=client.post("/api/try-on",headers=headers,json={"person_image":"p.png","garment_image":"g.png"})
    assert response.status_code==429

def test_try_on_submission_queues_owned_images(client, monkeypatch):
    monkeypatch.setenv("FAL_KEY", "test-provider-key")
    monkeypatch.setenv("TRYON_DAILY_LIMIT", "5")
    headers = account(client)
    person_name = "person.png"
    garment_name = "garment.png"
    api.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    image_bytes = b"\x89PNG\r\n\x1a\n" + b"test-image"
    (api.UPLOAD_DIR / person_name).write_bytes(image_bytes)
    (api.UPLOAD_DIR / garment_name).write_bytes(image_bytes)
    with api.db() as con:
        con.execute(
            "INSERT INTO user_uploads(filename,user_id) VALUES(?,?)",
            (person_name, 1),
        )
        con.execute(
            "INSERT INTO user_uploads(filename,user_id) VALUES(?,?)",
            (garment_name, 1),
        )
        con.commit()

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {
                "request_id": "queued-request-123",
                "status_url": "https://queue.fal.run/queued-request-123/status",
                "response_url": "https://queue.fal.run/queued-request-123",
            }

    class FakeAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers, json):
            assert url == f"{api.FAL_QUEUE}/{api.FAL_MODEL}"
            assert headers["Authorization"] == "Key test-provider-key"
            assert json["model_image"].startswith("data:image/png;base64,")
            assert json["garment_image"].startswith("data:image/png;base64,")
            assert json["enable_safety_checker"] is True
            return FakeResponse()

    monkeypatch.setattr(api.httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient())
    response = client.post(
        "/api/try-on",
        headers=headers,
        json={
            "person_image": person_name,
            "garment_image": garment_name,
            "category": "tops",
        },
    )

    assert response.status_code == 202
    assert response.json()["request_id"] == "queued-request-123"
    assert response.json()["status"] == "IN_QUEUE"
    with api.db() as con:
        job = con.execute(
            "SELECT user_id,status FROM tryon_jobs WHERE request_id=?",
            ("queued-request-123",),
        ).fetchone()
    assert job["user_id"] == 1
    assert job["status"] == "IN_QUEUE"


def test_try_on_submission_rejects_upload_owned_by_another_user(client, monkeypatch):
    monkeypatch.setenv("FAL_KEY", "test-provider-key")
    owner = account(client, "owner@example.com")
    stranger = account(client, "stranger@example.com")
    api.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = "private-person.png"
    (api.UPLOAD_DIR / filename).write_bytes(b"\x89PNG\r\n\x1a\n" + b"test")
    with api.db() as con:
        con.execute(
            "INSERT INTO user_uploads(filename,user_id) VALUES(?,?)",
            (filename, 1),
        )
        con.commit()
    response = client.post(
        "/api/try-on",
        headers=stranger,
        json={"person_image": filename, "garment_image": filename, "category": "tops"},
    )
    assert response.status_code == 404
    # Rejected uploads must release the quota reservation instead of consuming a paid try-on slot.
    with api.db() as con:
        remaining = con.execute("SELECT COUNT(*) AS count FROM tryon_jobs WHERE user_id=?", (2,)).fetchone()["count"]
    assert remaining == 0



def test_try_on_status_rejects_malformed_provider_json(client, monkeypatch):
    monkeypatch.setenv("FAL_KEY", "test-provider-key")
    headers = account(client)
    with api.db() as con:
        con.execute(
            "INSERT INTO tryon_jobs(request_id,user_id,status_url,response_url,status) VALUES(?,?,?,?,?)",
            ("malformed-status", 1, "https://queue.fal.run/status", "https://queue.fal.run/result", "IN_QUEUE"),
        )
        con.commit()

    class InvalidJsonResponse:
        status_code = 200

        @staticmethod
        def json():
            raise ValueError("not JSON")

    class FakeAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, headers):
            return InvalidJsonResponse()

    monkeypatch.setattr(api.httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient())
    response = client.get("/api/try-on/malformed-status", headers=headers)
    assert response.status_code == 502
    assert response.json()["detail"] == "Provider returned an invalid job status"

def test_try_on_status_reports_provider_model(client, monkeypatch):
    monkeypatch.setenv("FAL_KEY", "test-provider-key")
    headers = account(client)
    response = client.get("/api/try-on/status", headers=headers)
    assert response.status_code == 200
    assert response.json()["available"] is True
    assert response.json()["model"] == "fal-ai/fashn/tryon/v1.6"


def test_registration_does_not_create_account_when_jwt_secret_missing(client, monkeypatch):
    monkeypatch.setattr(api, "JWT_SECRET", "")
    response = client.post(
        "/api/auth/register",
        json={"email": "unconfigured@example.com", "password": "long-test-password"},
    )
    assert response.status_code == 503
    with api.db() as con:
        count = con.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
    assert count == 0


def test_wardrobe_rejects_another_users_uploaded_image(client):
    owner = account(client, "image-owner@example.com")
    stranger = account(client, "image-stranger@example.com")
    filename = "owner-private.png"
    api.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (api.UPLOAD_DIR / filename).write_bytes(b"\x89PNG\r\n\x1a\n" + b"private")
    with api.db() as con:
        con.execute("INSERT INTO user_uploads(filename,user_id) VALUES(?,?)", (filename, 1))
        con.commit()
    payload = {"name": "Private shirt", "category": "top", "color": "white", "image_url": filename}
    assert client.post("/api/wardrobe", headers=stranger, json=payload).status_code == 422
    own_item = client.post("/api/wardrobe", headers=stranger, json={**payload, "image_url": ""})
    assert own_item.status_code == 201
    assert client.patch(
        f"/api/wardrobe/{own_item.json()['id']}",
        headers=stranger,
        json={"image_url": filename},
    ).status_code == 422

def test_recommendations_rank_items_for_occasion_weather_style_and_color(client):
    response = client.post(
        "/api/recommendations",
        json={
            "occasion": "office",
            "style": "smart casual",
            "weather": "rainy",
            "preferred_colors": ["navy"],
            "wardrobe": [
                {"name": "White casual shirt", "category": "top", "color": "white", "season": "all-season", "occasion": "casual"},
                {"name": "Navy tailored shirt", "category": "top", "color": "navy", "season": "winter", "occasion": "office"},
                {"name": "Blue denim jeans", "category": "bottom", "color": "blue", "season": "all-season", "occasion": "casual"},
                {"name": "Navy tailored trousers", "category": "bottom", "color": "navy", "season": "winter", "occasion": "office"},
                {"name": "White casual sneakers", "category": "shoes", "color": "white", "season": "all-season", "occasion": "casual"},
                {"name": "Black leather loafers", "category": "shoes", "color": "black", "season": "winter", "occasion": "office"},
                {"name": "Black casual jacket", "category": "outerwear", "color": "black", "season": "all-season", "occasion": "office"},
                {"name": "Navy monsoon raincoat", "category": "outerwear", "color": "navy", "season": "monsoon", "occasion": "office"},
            ],
        },
    )
    assert response.status_code == 200
    assert response.json()["pieces"] == [
        "Navy tailored shirt",
        "Navy tailored trousers",
        "Black leather loafers",
        "Navy monsoon raincoat",
    ]



def png_bytes(color=(30, 120, 200)):
    buffer = io.BytesIO()
    Image.new("RGB", (32, 48), color).save(buffer, format="PNG")
    return buffer.getvalue()


def upload_png(client, headers, color):
    response = client.post("/api/uploads", headers=headers, files={"file": ("a.png", png_bytes(color), "image/png")})
    assert response.status_code == 201
    return response.json()["filename"]


class Reply:
    def __init__(self, status_code=200, data=None):
        self.status_code, self.data = status_code, data

    def json(self):
        return self.data


def fake_provider(monkeypatch, status=None, result=None, image_url="https://cdn.fashn.ai/x/output_0.png", post_error=None):
    """Stand in for fal.ai and its media host; everything else is the real application."""
    generated = png_bytes((10, 200, 30))

    class Media:
        status_code = 200
        headers = {"content-type": "image/png"}

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def aiter_bytes(self):
            yield generated

    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers, json):
            if post_error:
                raise post_error
            base = "https://queue.fal.run/job-1"
            return Reply(data={"request_id": "job-1", "status_url": base + "/status", "response_url": base})

        async def get(self, url, headers):
            if url.endswith("/status"):
                return status or Reply(data={"status": "COMPLETED"})
            return result or Reply(data={"images": [{"url": image_url}]})

        def stream(self, method, url):
            return Media()

    monkeypatch.setenv("FAL_KEY", "test-key")
    monkeypatch.setattr(api.httpx, "AsyncClient", Client)
    return generated


def start_try_on(client):
    headers = account(client)
    body = {"person_image": upload_png(client, headers, (1, 2, 3)), "garment_image": upload_png(client, headers, (4, 5, 6))}
    return headers, client.post("/api/try-on", headers=headers, json=body)


@pytest.mark.parametrize("host", ["cdn.fashn.ai", "v3.fal.media"])
def test_two_uploads_produce_a_downloadable_result(client, monkeypatch, host):
    generated = fake_provider(monkeypatch, image_url=f"https://{host}/x/output_0.png")
    headers, started = start_try_on(client)
    assert started.status_code == 202
    done = client.get("/api/try-on/job-1", headers=headers).json()
    assert done["status"] == "COMPLETED"
    assert client.get(done["images"][0]["url"], headers=headers).content == generated


def test_result_from_untrusted_host_is_rejected(client, monkeypatch):
    fake_provider(monkeypatch, image_url="https://cdn.fashn.ai.example.com/output.png")
    headers, _ = start_try_on(client)
    assert client.get("/api/try-on/job-1", headers=headers).status_code == 502


@pytest.mark.parametrize("failure", [
    {"status": Reply(data={"status": "COMPLETED", "error": "boom"})},
    {"result": Reply(422, {})},
])
def test_model_failure_is_reported_as_failed(client, monkeypatch, failure):
    fake_provider(monkeypatch, **failure)
    headers, _ = start_try_on(client)
    for _ in range(2):
        response = client.get("/api/try-on/job-1", headers=headers)
        assert response.json()["status"] == "FAILED"
        assert response.json()["error"]


def test_provider_timeout_returns_504_and_releases_quota(client, monkeypatch):
    fake_provider(monkeypatch, post_error=api.httpx.ReadTimeout("slow"))
    _, started = start_try_on(client)
    assert started.status_code == 504
    with api.db() as con:
        assert con.execute("SELECT COUNT(*) AS n FROM tryon_jobs").fetchone()["n"] == 0


def test_missing_image_is_rejected(client, monkeypatch):
    fake_provider(monkeypatch)
    headers = account(client)
    response = client.post("/api/try-on", headers=headers, json={"person_image": "only-one.png"})
    assert response.status_code == 422


def test_damaged_image_is_rejected(client):
    headers = account(client)
    files = {"file": ("a.png", b"\x89PNG\r\n\x1a\nnot really", "image/png")}
    assert client.post("/api/uploads", headers=headers, files=files).status_code == 415



def test_gemini_recommendations_use_only_wardrobe_items(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr(
        api,
        "gemini_generate",
        lambda prompt, image_bytes=None, image_mime=None: (
            '{"title":"College look","pieces":["White shirt","Blue jeans","White sneakers"],'
            '"styling_tip":"Keep the palette balanced."}'
        ),
    )
    response = client.post(
        "/api/recommendations",
        json={
            "occasion": "college",
            "style": "smart casual",
            "weather": "mild",
            "wardrobe": [
                {"name": "White shirt", "category": "top", "color": "white"},
                {"name": "Blue jeans", "category": "bottom", "color": "blue"},
                {"name": "White sneakers", "category": "shoes", "color": "white"},
            ],
        },
    )
    assert response.status_code == 200
    assert response.json()["pieces"] == ["White shirt", "Blue jeans", "White sneakers"]
    assert response.json()["disclaimer"].startswith("AI styling recommendation")


def test_gemini_image_analysis_requires_owned_upload_and_key(client, monkeypatch):
    headers = account(client, "gemini-image@example.com")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    upload = client.post(
        "/api/uploads",
        headers=headers,
        files={"file": ("shirt.png", png_bytes(), "image/png")},
    )
    assert upload.status_code == 201
    response = client.post(
        "/api/analyze-image",
        headers=headers,
        json={"image": upload.json()["filename"], "purpose": "identify"},
    )
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]
