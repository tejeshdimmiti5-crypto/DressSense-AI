import os
from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def test_health():
    assert client.get("/health").json()["status"]=="ok"

def test_wardrobe_crud():
    created=client.post("/api/wardrobe",json={"name":"White shirt","category":"top","color":"white"})
    assert created.status_code==201
    item=created.json()
    assert client.patch(f"/api/wardrobe/{item['id']}",json={"color":"cream"}).json()["color"]=="cream"
    assert client.delete(f"/api/wardrobe/{item['id']}").status_code==204

def test_recommendation():
    response=client.post("/api/recommendations",json={"occasion":"college","style":"smart casual","weather":"mild"})
    assert response.status_code==200
    assert len(response.json()["pieces"])>=2

def test_color_match():
    assert "navy" in client.post("/api/color-match",json={"base_color":"white"}).json()["matches"]

def test_missing_wardrobe_item():
    assert client.delete("/api/wardrobe/999999").status_code==404
