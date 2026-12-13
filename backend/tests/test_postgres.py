import os
import uuid

import pytest
from fastapi.testclient import TestClient

from app import main as api


@pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="PostgreSQL integration database is not configured")
def test_postgres_registration_wardrobe_and_account_isolation(monkeypatch):
    monkeypatch.setattr(api, "DATABASE_URL", os.environ["DATABASE_URL"])
    monkeypatch.setattr(api, "JWT_SECRET", "postgres-integration-test-secret")
    api.init_db()

    email = f"pg-{uuid.uuid4().hex}@example.com"
    other_email = f"pg-other-{uuid.uuid4().hex}@example.com"
    try:
        with TestClient(api.app) as client:
            first = client.post("/api/auth/register", json={"email": email, "password": "long-test-password"})
            second = client.post("/api/auth/register", json={"email": other_email, "password": "long-test-password"})
            assert first.status_code == 201
            assert second.status_code == 201
            first_headers = {"Authorization": "Bearer " + first.json()["access_token"]}
            second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}

            created = client.post(
                "/api/wardrobe",
                headers=first_headers,
                json={"name": "Postgres test shirt", "category": "top", "color": "navy"},
            )
            assert created.status_code == 201
            item_id = created.json()["id"]
            assert client.get("/api/wardrobe", headers=second_headers).json() == []
            updated = client.patch(
                f"/api/wardrobe/{item_id}", headers=first_headers, json={"color": "blue"}
            )
            assert updated.status_code == 200
            assert updated.json()["color"] == "blue"
            assert client.delete(f"/api/wardrobe/{item_id}", headers=first_headers).status_code == 204
    finally:
        with api.db() as con:
            con.execute("DELETE FROM wardrobe WHERE user_id IN (SELECT id FROM users WHERE email IN (?, ?))", (email, other_email))
            con.execute("DELETE FROM tryon_jobs WHERE user_id IN (SELECT id FROM users WHERE email IN (?, ?))", (email, other_email))
            con.execute("DELETE FROM user_uploads WHERE user_id IN (SELECT id FROM users WHERE email IN (?, ?))", (email, other_email))
            con.execute("DELETE FROM users WHERE email IN (?, ?)", (email, other_email))
            con.commit()
