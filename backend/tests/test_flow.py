import os
import secrets
import tempfile
import time
from pathlib import Path

tmp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL=os.environ.get("ISOLATED_TEST_DB")
    or "sqlite:///" + tmp.name + "/test.db",
    DATA_DIR=tmp.name,
    APP_SECRET=secrets.token_hex(32),
    DEMO_PASSWORD=secrets.token_hex(16),
    DEMO="true",
)
import pymupdf
import pytest
from backend.app import media
from backend.app.db import Base, Session, engine
from backend.app.graph import Spec, extract
from backend.app.main import app
from backend.app.seed import seed
from fastapi.testclient import TestClient

Base.metadata.create_all(engine)
with Session() as db:
    seed(db)
    seed(db, "Other", "other")
p = Path("data/synthetic_samples")


def user(name):
    c = TestClient(app, headers={"X-Field": "1"})
    assert (
        c.post(
            "/api/v1/login",
            json={"name": name, "password": os.environ["DEMO_PASSWORD"]},
        ).status_code
        == 200
    )
    return c


def test_journey():
    w = user("worker")
    s = user("supervisor")
    a = user("admin")
    other = user("othersupervisor")
    assert w.post("/api/v1/refresh").is_success
    assert w.get("/api/v1/analytics").status_code == 403
    assert w.get("/api/v1/users").status_code == 403
    t = w.get("/api/v1/tasks").json()[0]
    url = "/api/v1/tasks/" + t["id"]
    assert other.get(url).status_code == 404
    assert other.get(url + "/report.pdf").status_code == 404

    def act(c, action, field="", code=200):
        r = c.post(
            url + "/actions",
            json={
                "action": action,
                "field": field,
                "comment": "Check the label",
                "rev": t["rev"],
            },
        )
        assert r.status_code == code, r.text
        if code == 200:
            t.update(r.json())

    def capture(field, data, mime="text/plain", key=None):
        r = w.post(
            url + "/evidence",
            data={
                "client": key or secrets.token_hex(10),
                "field": field,
                "previous": t["fields"][field].get("evidence", ""),
            },
            files={"file": ("sample", data, mime)},
        )
        assert r.is_success, r.text
        t.update(r.json())
        return t["history"][-1]

    act(w, "start")
    act(w, "submit", code=409)
    act(w, "accept", code=403)
    capture("equipment", "Photo తీసాను, serial number A102.")
    capture("document", (p / "order.pdf").read_bytes(), "application/pdf")
    capture("plate", (p / "blur.png").read_bytes(), "image/png")
    assert "Blurred" in t["fields"]["plate"]["reason"]
    old = capture("plate", (p / "A120.png").read_bytes(), "image/png")
    assert len(t["conflicts"]) == 3
    act(w, "confirm", "plate", 409)
    capture("plate", (p / "A102.png").read_bytes(), "image/png")
    assert not t["conflicts"]
    for k in ["plate", "document", "equipment"]:
        act(w, "confirm", k)
    capture("count", "5 kg")
    assert "count" in t["pending"]
    capture("count", "5 panels")
    assert t["calculation"].startswith("10 ")
    capture("site", "SI-01", key="sync-test")
    rev = t["rev"]
    capture("site", "SI-01", key="sync-test")
    assert t["rev"] == rev
    assert t["pending"] == ["overview"]
    capture("overview", (p / "A102.png").read_bytes(), "image/png")
    assert "duplicate" in t["fields"]["overview"]["reason"]
    capture("overview", (p / "SITE.png").read_bytes(), "image/png")
    capture("remarks", "Is the panel safe?")
    assert t["open"] and not t["complete"]
    act(w, "escalate")
    act(s, "resolve")
    assert t["complete"]
    act(w, "submit")
    act(s, "return")
    capture("site", "SI-02")
    act(w, "submit")
    path = url + "/files/" + old["evidence"]
    assert (
        s.get(path).content == (p / "A120.png").read_bytes()
        and other.get(path).status_code == 404
    )
    act(s, "accept")
    assert s.get(url + "/report.json").json()["status"] == "Accepted"
    raw = s.get(url + "/report.pdf").content
    with pymupdf.open(stream=raw, filetype="pdf") as d:
        assert "Accepted" in d[0].get_text()
        for page in d:
            assert all(b[2] <= 596 for b in page.get_text("blocks"))
    assert a.get("/api/v1/analytics").json()["accepted"] == 1
    assert a.get("/api/v1/export.csv").is_success
    assert (
        w.post("/api/v1/logout").is_success
        and w.get("/api/v1/tasks").status_code == 401
    )
    Path("var").mkdir(exist_ok=True)
    Path("var/sample.pdf").write_bytes(raw)
    print("Journey ms", [(e["field"], e["ms"]) for e in t["history"] if "ms" in e])


def test_pack():
    a = user("admin")
    pack = a.get("/api/v1/packs").json()[0]["data"]
    assert (
        a.post("/api/v1/packs", json={**pack, "python": "forbidden"}).status_code == 422
    )
    pack["version"] = 2
    r = a.post("/api/v1/packs", json=pack)
    assert r.is_success
    assert a.post("/api/v1/packs/" + r.json() + "/activate").is_success
    assert a.get("/api/v1/tasks").json()


@pytest.mark.parametrize(
    "phrase",
    [
        "Serial A102",
        "నంబర్ A102",
        "क्रमांक A102",
        "Photo తీసాను A102",
        "नंबर A one zero two",
        "A102 and A120",
    ],
)
def test_extract(phrase):
    step = Spec.model_validate_json(
        Path("taskpacks/demo/solar.json").read_text(encoding="utf8")
    ).steps[1]
    assert extract(step, phrase) == (None if "and" in phrase else "A102")


def test_audio(monkeypatch):
    if not Path("var/models/tiny/model.bin").exists():
        pytest.skip("Download model")
    monkeypatch.setattr(media, "root", Path("var"))
    start = time.perf_counter()
    text, _lang = media.hear((p / "english.wav").read_bytes(), "en")
    print("English synthetic", text, time.perf_counter() - start)
    assert "A102" in text


def teardown_module():
    engine.dispose()
    tmp.cleanup()
