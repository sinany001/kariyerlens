import os

import pytest
from fastapi.testclient import TestClient

from .conftest import SAMPLES


@pytest.fixture(scope="module")
def client():
    from app.database import Base, engine
    from app.main import app

    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("test_kariyerlens.db"):
        os.remove("test_kariyerlens.db")


def _auth(client, email="student@example.com"):
    r = client.post("/api/auth/register", json={"email": email, "full_name": "Test Student", "password": "supersecret1"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_full_flow(client):
    h = _auth(client)
    assert client.get("/api/auth/me", headers=h).json()["preferred_language"] == "tr"

    cv_bytes = (SAMPLES / "cv_tr_ayse.txt").read_bytes()
    r = client.post("/api/cvs", headers=h, files={"file": ("ayse.txt", cv_bytes, "text/plain")})
    assert r.status_code == 201, r.text
    cv_id = r.json()["id"]

    r = client.post("/api/jobs", headers=h, json={"title": "Data Intern", "company": "Anadolu Finans",
                                                   "text": (SAMPLES / "job_tr_data_intern.txt").read_text()})
    assert r.status_code == 201
    job_id = r.json()["id"]

    r = client.post("/api/analyses", headers=h, json={"cv_id": cv_id, "job_id": job_id, "output_language": "en"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["recommendation_source"] == "rules"
    assert body["result"]["recommendations"] and body["result"]["roadmap"]
    assert body["job_title"] == "Data Intern"

    listing = client.get("/api/analyses", headers=h).json()
    assert [a["id"] for a in listing] == [body["id"]]


def test_auth_required_and_isolation(client):
    assert client.get("/api/cvs").status_code == 401
    h1 = _auth(client, "a@example.com")
    h2 = _auth(client, "b@example.com")
    r = client.post("/api/cvs", headers=h1, files={"file": ("cv.txt", (SAMPLES / "cv_en_mehmet.txt").read_bytes())})
    cv_id = r.json()["id"]
    assert client.get(f"/api/cvs/{cv_id}", headers=h2).status_code == 404


def test_login_and_bad_password(client):
    _auth(client, "c@example.com")
    assert client.post("/api/auth/login", json={"email": "c@example.com", "password": "wrongpass1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "C@example.com", "password": "supersecret1"}).status_code == 200


def test_rejects_unsupported_file(client):
    h = _auth(client, "d@example.com")
    r = client.post("/api/cvs", headers=h, files={"file": ("cv.png", b"\x89PNG....", "image/png")})
    assert r.status_code == 422


def test_analysis_uses_current_parser_for_stored_cvs(client):
    from app.database import SessionLocal
    from app.models import CV

    h = _auth(client, "e@example.com")
    cv_id = client.post("/api/cvs", headers=h, files={"file": ("cv.txt", (SAMPLES / "cv_tr_ayse.txt").read_bytes())}).json()["id"]
    job_id = client.post("/api/jobs", headers=h, json={"title": "FE", "text": (SAMPLES / "job_en_frontend_intern.txt").read_text()}).json()["id"]
    with SessionLocal() as db:  # simulate a CV stored by an older parser version
        cv = db.get(CV, cv_id)
        cv.parsed = {**cv.parsed, "skills": {}}
        db.commit()
    r = client.post("/api/analyses", headers=h, json={"cv_id": cv_id, "job_id": job_id})
    assert r.json()["result"]["skills"]["matched"]
    assert client.get(f"/api/cvs/{cv_id}", headers=h).json()["parsed"]["skills"]
