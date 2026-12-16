"""Hidden tests for the FastAPI notes API, run in-process with Starlette's TestClient (no network)."""
import importlib.util
import os
import sys

import pytest
from fastapi.testclient import TestClient

HERE = os.path.dirname(os.path.abspath(__file__))
def load_app():
    # fresh import of the submitted file for every test, so in-memory notes never leak between tests
    sys.modules.pop("notes_under_test", None)
    spec = importlib.util.spec_from_file_location("notes_under_test", os.path.join(HERE, "code.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["notes_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod.app


@pytest.fixture()
def client():
    with TestClient(load_app()) as c:
        yield c


def create(client, title, content):
    return client.post("/notes", json={"title": title, "content": content})


def test_01_empty_list(client):
    r = client.get("/notes")
    assert r.status_code == 200 and r.json() == []


def test_02_create_returns_201_and_note(client):
    r = create(client, "Shopping", "Milk and bread")
    assert r.status_code == 201
    n = r.json()
    assert n["id"] == 1 and n["title"] == "Shopping" and n["content"] == "Milk and bread"


def test_03_ids_increase(client):
    a = create(client, "A", "a").json()
    b = create(client, "B", "b").json()
    assert b["id"] == a["id"] + 1


def test_04_list_in_creation_order(client):
    for t in ["One", "Two", "Three"]:
        create(client, t, t.lower())
    titles = [n["title"] for n in client.get("/notes").json()]
    assert titles == ["One", "Two", "Three"]


def test_05_get_one(client):
    n = create(client, "Read", "Chapter 3").json()
    r = client.get("/notes/%d" % n["id"])
    assert r.status_code == 200 and r.json()["content"] == "Chapter 3"


def test_06_get_missing_404(client):
    assert client.get("/notes/999").status_code == 404


def test_07_update(client):
    n = create(client, "Old", "old text").json()
    r = client.put("/notes/%d" % n["id"], json={"title": "New", "content": "new text"})
    assert r.status_code == 200
    assert r.json()["id"] == n["id"] and r.json()["title"] == "New" and r.json()["content"] == "new text"
    assert client.get("/notes/%d" % n["id"]).json()["title"] == "New"


def test_08_update_missing_404(client):
    assert client.put("/notes/999", json={"title": "x", "content": "y"}).status_code == 404


def test_09_delete(client):
    n = create(client, "Temp", "t").json()
    r = client.delete("/notes/%d" % n["id"])
    assert r.status_code == 204 and r.content == b""
    assert client.get("/notes/%d" % n["id"]).status_code == 404


def test_10_delete_missing_404(client):
    assert client.delete("/notes/999").status_code == 404


def test_11_deleted_id_not_reused(client):
    a = create(client, "A", "a").json()
    client.delete("/notes/%d" % a["id"])
    b = create(client, "B", "b").json()
    assert b["id"] > a["id"]


def test_12_empty_title_422(client):
    assert create(client, "", "no title").status_code == 422
    n = create(client, "Ok", "x").json()
    assert client.put("/notes/%d" % n["id"], json={"title": "", "content": "x"}).status_code == 422

def test_13_missing_title_422(client):
    assert client.post("/notes", json={"content": "no title field"}).status_code == 422
    nid = create(client, "Ok", "x").json()["id"]
    assert client.put("/notes/%d" % nid, json={"content": "no title field"}).status_code == 422
