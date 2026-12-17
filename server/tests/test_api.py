from io import BytesIO
from types import SimpleNamespace

from fastapi.testclient import TestClient
from PIL import Image

from server import main


client = TestClient(main.app)


def image_bytes(color=(30, 120, 200)):
    buffer = BytesIO()
    Image.new("RGB", (32, 48), color).save(buffer, format="PNG")
    return buffer.getvalue()


def payload():
    return {
        "person_image": ("person.png", image_bytes(), "image/png"),
        "garment_image": ("garment.png", image_bytes((200, 80, 30)), "image/png"),
    }


def test_health_reports_api_and_weight_state():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "model_loaded" in response.json()


def test_try_on_returns_png_and_passes_selected_options(monkeypatch):
    seen = {}

    def fake_inference(person, garment, category, garment_photo_type):
        seen.update(category=category, garment_photo_type=garment_photo_type)
        assert person.mode == "RGB"
        assert garment.mode == "RGB"
        return SimpleNamespace(images=[Image.new("RGB", (16, 24), (10, 20, 30))])

    monkeypatch.setattr(main, "API_KEY", "")
    monkeypatch.setattr(main, "run_inference", fake_inference)
    response = client.post(
        "/api/try-on",
        files=payload(),
        data={"category": "one-pieces", "garment_photo_type": "flat-lay"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert Image.open(BytesIO(response.content)).size == (16, 24)
    assert seen == {"category": "one-pieces", "garment_photo_type": "flat-lay"}


def test_try_on_rejects_unknown_category_before_inference(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "")
    response = client.post(
        "/api/try-on",
        files=payload(),
        data={"category": "shoes", "garment_photo_type": "model"},
    )
    assert response.status_code == 422


def test_try_on_rejects_unknown_garment_photo_type(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "")
    response = client.post(
        "/api/try-on",
        files=payload(),
        data={"category": "tops", "garment_photo_type": "catalog"},
    )
    assert response.status_code == 422


def test_try_on_rejects_non_image_upload(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "")
    files = payload()
    files["person_image"] = ("person.txt", b"not an image", "text/plain")
    response = client.post(
        "/api/try-on",
        files=files,
        data={"category": "tops", "garment_photo_type": "model"},
    )
    assert response.status_code == 415


def test_configured_api_key_is_required(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "test-secret")
    response = client.post(
        "/api/try-on",
        files=payload(),
        data={"category": "tops", "garment_photo_type": "model"},
    )
    assert response.status_code == 401
