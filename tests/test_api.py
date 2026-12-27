import json
import os
import secrets
import time
from pathlib import Path

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

os.environ.update(
    DATABASE_URL="sqlite://", JWT_SECRET=secrets.token_hex(32), API_PASSWORD=secrets.token_hex(12)
)
from app import db
from app.main import app

LOGIN = {"username": "demo", "password": os.environ["API_PASSWORD"]}
CYCLE = json.loads(Path("examples/cycle.json").read_text())


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setattr(db, "engine", engine)
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(app) as client:
        yield client
    engine.dispose()


@pytest.fixture
def auth(client):
    response = client.post("/login", json=LOGIN)
    assert response.status_code == 200
    token = response.json()["access_token"]
    claims = jwt.decode(token, os.environ["JWT_SECRET"], algorithms=["HS256"])
    assert claims["sub"] == "demo" and claims["exp"] > time.time()
    return {"Authorization": f"Bearer {token}"}


def test_info_and_docs(client):
    response = client.get("/info")
    assert response.status_code == 200 and "SOH" in response.json()["description"]
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json").json()
    assert "Discharge" in spec["components"]["schemas"]
    assert "PredictionOut" in spec["components"]["schemas"]


@pytest.mark.parametrize(
    "example,expected",
    [
        ("cycle", 93.34),
        ("full_cycle", 93.34),
        ("aged", 67.95),
    ],
)
def test_forward(client, auth, example, expected):
    body = json.loads(Path(f"examples/{example}.json").read_text())
    response = client.post("/forward", json=body, headers=auth)
    assert response.status_code == 200
    assert response.json() == {"id": 1, "battery_id": "B0018", "soh_percent": expected}
    assert client.get("/history", headers=auth).json() == [response.json()]


@pytest.mark.parametrize(
    "bad",
    [
        {"time_s": [0, 1]},
        {"time_s": [0] * 10},
        {"current_a": 1},
        {"voltage_v": [4.1] * 10},
        {"voltage_v": [3.0, 3.3, 3.6, 3.9, 4.2] * 2},
        {"time_s": list(range(10))},
        {"capacity_ah": 2},
        {"battery_id": ""},
    ],
)
def test_invalid_cycle_does_not_write(client, auth, bad):
    assert client.post("/forward", json=CYCLE | bad, headers=auth).status_code == 422
    assert client.get("/history", headers=auth).json() == []


def test_wrong_login(client):
    for bad in ({"password": "wrong"}, {"username": "other"}):
        assert client.post("/login", json=LOGIN | bad).status_code == 401


def test_invalid_jwt_and_protected_delete(client, auth):
    saved = client.post("/forward", json=CYCLE, headers=auth).json()
    valid = {"sub": "demo", "exp": int(time.time()) + 600}
    secret = os.environ["JWT_SECRET"]
    tokens = [
        None,
        "invalid",
        jwt.encode(valid, secrets.token_hex(32)),
        jwt.encode(valid | {"exp": 1}, secret),
        jwt.encode({"sub": "demo"}, secret),
        jwt.encode({"exp": valid["exp"]}, secret),
        jwt.encode(valid | {"sub": "nobody"}, secret),
    ]
    for token in tokens:
        headers = {} if token is None else {"Authorization": f"Bearer {token}"}
        assert client.delete("/history/1", headers=headers).status_code == 401
        assert client.get("/history", headers=headers).status_code == 401
        assert client.post("/forward", json=CYCLE, headers=headers).status_code == 401
        assert client.get("/history", headers=auth).json() == [saved]
    assert client.delete("/history/1", headers=auth).status_code == 204
    assert client.get("/history", headers=auth).json() == []
    assert client.delete("/history/1", headers=auth).status_code == 404


def test_foreign_row(client, auth):
    with Session(db.engine) as session:
        db.save(session, "other", "A", 85.0)
    assert client.get("/history", headers=auth).json() == []
    assert client.delete("/history/1", headers=auth).status_code == 403


def test_filter_before_pagination(client, auth):
    for battery in ("B", "A", "B", "A", "A", "B", "A"):
        data = CYCLE | {"battery_id": battery}
        assert client.post("/forward", json=data, headers=auth).status_code == 200
    for offset, ids in [(0, [2, 4]), (2, [5, 7]), (4, [])]:
        params = {"battery_id": "A", "limit": 2, "offset": offset}
        page = client.get("/history", params=params, headers=auth)
        assert page.status_code == 200
        assert [row["id"] for row in page.json()] == ids
    assert client.get("/history?battery_id=none", headers=auth).json() == []
    for query in ("limit=0", "limit=-1", "offset=-1"):
        assert client.get("/history?" + query, headers=auth).status_code == 422
