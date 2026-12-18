import collections
import csv
import hashlib
import io
import json
import logging
import os
import time
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, Form, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from .auth import Credentials, Field, current, hashpw, info, register, require
from .db import (
    Event,
    Evidence,
    Login,
    Org,
    Pack,
    Session,
    Task,
    User,
    root,
    session,
    uid,
)
from .graph import Spec, Strict, assess
from .media import process
from .reports import pdf

app = FastAPI(title="FieldSathi AI", version="1.0.0")
from fastapi import Header


def write_header(x_field: str = Header("1", description="Send 1 on mutations")):
    return x_field


api = APIRouter(prefix="/api/v1", dependencies=[Depends(write_header)])
register(api)
DB = Depends(session)
ME = Depends(current)
limits = collections.Counter()


@app.middleware("http")
async def trace(req: Request, call_next):
    rid = uid()
    now = time.perf_counter()
    if req.method not in ("GET", "HEAD") and req.headers.get("x-field") != "1":
        return JSONResponse({"detail": "Use X-Field: 1"}, 403)
    if req.method == "POST" and not req.headers.get("content-length", "").isdigit():
        return JSONResponse(
            {"detail": "Send a bounded request with Content-Length"}, 411
        )
    if int(req.headers.get("content-length", "0") or 0) > 11000000:
        return JSONResponse({"detail": "10 MB maximum"}, 413)
    key = (req.client.host, req.url.path.endswith("/login"), int(time.time() / 60))
    limits[key] += 1
    if limits[key] > (30 if key[1] else 600):
        return JSONResponse({"detail": "Try again shortly"}, 429)
    if len(limits) > 2048:
        for k in list(limits):
            if k[2] < key[2]:
                del limits[k]
    res = await call_next(req)
    res.headers["X-Request-ID"] = rid
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["Cache-Control"] = "no-store"
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            {
                "request": rid,
                "status": res.status_code,
                "ms": round(1000 * (time.perf_counter() - now)),
            }
        )
    )
    return res


@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    return JSONResponse(
        {"detail": "Invalid request: " + str(exc.errors()[0]["loc"])}, 422
    )


@app.exception_handler(IntegrityError)
@app.exception_handler(StaleDataError)
async def conflict(req, exc):
    return JSONResponse({"detail": "Duplicate or changed record. Reload."}, 409)


@api.get("/health")
def health(db: Session = DB):
    db.query(Org).first()
    return {"status": "ok"}


def scoped(db, u):
    q = db.query(Task).filter_by(org=u.org)
    if u.role == "worker":
        q = q.filter_by(worker=u.id)
    if u.role == "supervisor":
        q = q.filter_by(supervisor=u.id)
    return q


def task(db, u, tid):
    t = scoped(db, u).filter_by(id=tid).first()
    require(t, 404, "Unknown assignment")
    return t


def events(db, t):
    return (
        db.query(Event)
        .filter_by(task=t.id, org=t.org)
        .order_by(Event.created, Event.id)
        .all()
    )


def status(t):
    return dict(
        id=t.id, title=t.title, status=t.status, rev=t.rev, created=t.created, **t.state
    )


def detail(db, t):
    hist = [
        dict(
            id=e.id,
            at=e.created,
            actor=db.get(User, e.actor).name,
            action=e.action,
            **e.body,
        )
        for e in events(db, t)
    ]
    return {
        **status(t),
        "organization": db.get(Org, t.org).name,
        "worker": db.get(User, t.worker).name,
        "supervisor": db.get(User, t.supervisor).name,
        "pack": db.get(Pack, t.pack).data,
        "history": hist,
        "scope": "Documentation only. No professional certification.",
    }


def save(db, t, u, action, body, client=None):
    e = Event(org=u.org, task=t.id, actor=u.id, action=action, body=body, client=client)
    db.add(e)
    db.flush()
    return e


def finish(db, t):
    t.state = assess(
        db.get(Pack, t.pack).data,
        [dict(action=x.action, **x.body) for x in events(db, t)],
    )
    from sqlalchemy.orm.attributes import flag_modified

    flag_modified(t, "state")
    db.commit()
    return detail(db, t)


@api.get("/tasks")
def tasks(offset: int = 0, limit: int = 50, u: User = ME, db: Session = DB):
    return [
        status(t)
        for t in scoped(db, u)
        .order_by(Task.created.desc())
        .offset(max(offset, 0))
        .limit(min(max(limit, 1), 100))
    ]


@api.get("/tasks/{tid}")
def get(tid: str, u: User = ME, db: Session = DB):
    return detail(db, task(db, u, tid))


class Assignment(Strict):
    title: str = Field(min_length=2, max_length=100)
    worker: str
    supervisor: str
    pack: str


@api.post("/tasks")
def assign(data: Assignment, u: User = ME, db: Session = DB):
    require(u.role == "admin")
    for r in ("worker", "supervisor"):
        require(
            db.query(User)
            .filter_by(id=getattr(data, r), org=u.org, active=True, role=r)
            .first()
        )
    p = db.query(Pack).filter_by(id=data.pack, org=u.org, active=True).first()
    require(p)
    t = Task(org=u.org, state=assess(p.data, []), **data.model_dump())
    db.add(t)
    db.flush()
    save(db, t, u, "assigned", {})
    db.commit()
    return status(t)


@api.post("/tasks/{tid}/evidence")
def capture(
    tid: str,
    file: UploadFile,
    field: str = Form(),
    client: str = Form(min_length=8, max_length=100),
    previous: str = Form(""),
    lang: str = Form("auto"),
    u: User = ME,
    db: Session = DB,
):
    t = task(db, u, tid)
    require(u.role == "worker")
    replay = db.query(Event).filter_by(task=tid, client=client).first()
    if replay:
        require(
            replay.body.get("field") == field
            and replay.body.get("digest")
            == hashlib.sha256(file.file.read(10000001)).hexdigest(),
            409,
            "Different content under the same sync ID",
        )
        return detail(db, t)
    require(t.status in ("Assigned", "Active", "Returned"), 409, "Task locked")
    step = next(
        (
            x
            for x in Spec.model_validate(db.get(Pack, t.pack).data).steps
            if x.id == field
        ),
        None,
    )
    require(step, 422, "Unknown requirement")
    require(
        previous == t.state["fields"][field].get("evidence", ""),
        409,
        "Field changed. Compare before replacing.",
    )
    raw = file.file.read(10000001)
    require(0 < len(raw) <= 10000000, 413, "Empty or larger than 10 MB")
    digest = hashlib.sha256(raw).hexdigest()
    mime = (file.content_type or "").split(";")[0]
    prior = (
        db.query(Evidence)
        .filter_by(org=u.org, task=tid, digest=digest, purged=False)
        .all()
    )
    start = time.perf_counter()
    signature = "v1:" + lang + ":" + os.getenv("MODEL", "tiny") + ":" + mime
    cache = next(
        (
            e
            for e in prior
            if e.field == field
            and e.result.get("signature") == signature
            and not e.result.get("reason")
        ),
        None,
    )
    try:
        result = dict(cache.result) if cache else process(step, raw, mime, lang)
    except Exception as exc:
        raise_error(type(exc).__name__)
    result["signature"] = signature
    if any(e.field != field for e in prior) and mime.startswith("image/"):
        result["reason"] = "Possible duplicate across steps. Capture a distinct photo."
    elapsed = round((time.perf_counter() - start) * 1000, 2)
    eid = uid()
    body = dict(
        field=field,
        evidence=eid,
        previous=previous,
        digest=digest,
        mime=mime,
        size=len(raw),
        ms=elapsed,
        cache=bool(cache),
        duplicate=bool(prior),
        **result,
    )
    t.status = "Active"
    event = save(db, t, u, "capture", body, client)
    db.add(
        Evidence(
            id=eid,
            task=tid,
            event=event.id,
            field=field,
            org=u.org,
            digest=digest,
            mime=mime,
            size=len(raw),
            result=result,
            elapsed=elapsed,
        )
    )
    path = root / eid
    path.write_bytes(raw)
    try:
        return finish(db, t)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def raise_error(kind):
    require(
        False,
        422,
        "Unreadable or unsupported evidence (" + kind + "). Check format or retry.",
    )


@api.get("/tasks/{tid}/files/{eid}")
def download(tid: str, eid: str, u: User = ME, db: Session = DB):
    task(db, u, tid)
    e = db.query(Evidence).filter_by(id=eid, task=tid, org=u.org, purged=False).first()
    require(e and (root / e.id).exists(), 404, "File unavailable")
    require(
        hashlib.sha256((root / e.id).read_bytes()).hexdigest() == e.digest,
        409,
        "Integrity mismatch",
    )
    import mimetypes

    return FileResponse(
        root / e.id,
        media_type=e.mime,
        filename=e.id + (mimetypes.guess_extension(e.mime) or ".bin"),
    )


class Action(Strict):
    action: Literal[
        "start",
        "confirm",
        "submit",
        "escalate",
        "return",
        "accept",
        "comment",
        "resolve",
    ]
    rev: int
    field: str = ""
    comment: str = Field(default="", max_length=1500)


@api.post("/tasks/{tid}/actions")
def action(tid: str, data: Action, u: User = ME, db: Session = DB):
    t = task(db, u, tid)
    a = data.action
    body = {"comment": data.comment}
    require(data.rev == t.rev and t.status != "Accepted", 409, "Refresh this task")
    if a in ("start", "confirm", "submit", "escalate"):
        require(u.role == "worker")
        require(
            t.status not in ("Submitted", "Escalated"), 409, "Already with reviewer"
        )
        if a == "confirm":
            f = t.state["fields"].get(data.field)
            require(
                f and f["reason"].startswith("Confirm"), 409, "Resolve evidence first"
            )
            body.update(field=data.field, evidence=f["evidence"], value=f["value"])
        if a == "submit":
            require(t.state["complete"], 409, "Mandatory checks outstanding")
        t.status = {"submit": "Submitted", "escalate": "Escalated"}.get(a, "Active")
    else:
        require(u.role == "supervisor")
        if a == "accept":
            require(
                t.status == "Submitted" and t.state["complete"],
                409,
                "Incomplete dossier",
            )
            t.status = "Accepted"
        else:
            require(data.comment, 422, "Enter review notes")
            if a in ("return", "resolve"):
                t.status = "Returned"
    save(db, t, u, a, body)
    return finish(db, t)


@api.get("/tasks/{tid}/report.{fmt}")
def report(tid: str, fmt: Literal["json", "pdf"], u: User = ME, db: Session = DB):
    d = detail(db, task(db, u, tid))
    if fmt == "json":
        return d
    return Response(
        pdf(d),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="visit-{tid}.pdf"'},
    )


@api.get("/users")
def users(u: User = ME, db: Session = DB):
    require(u.role == "admin")
    return [info(x) for x in db.query(User).filter_by(org=u.org)]


class Account(Credentials):
    role: Literal["worker", "supervisor", "admin"]


@api.post("/users")
def create(body: Account, u: User = ME, db: Session = DB):
    require(u.role == "admin")
    x = User(
        org=u.org, name=body.name, role=body.role, password=hashpw.hash(body.password)
    )
    db.add(x)
    db.commit()
    return info(x)


@api.post("/users/{user}/toggle")
def toggle(user: str, u: User = ME, db: Session = DB):
    require(u.role == "admin" and user != u.id)
    x = db.query(User).filter_by(id=user, org=u.org).first()
    require(x)
    x.active = not x.active
    db.query(Login).filter_by(user=user).delete()
    db.commit()
    return info(x)


@api.get("/packs")
def packs(u: User = ME, db: Session = DB):
    require(u.role == "admin")
    return [
        {"id": x.id, "active": x.active, "data": x.data}
        for x in db.query(Pack).filter_by(org=u.org)
    ]


@api.post("/packs")
def newpack(data: Spec, u: User = ME, db: Session = DB):
    require(u.role == "admin")
    p = Pack(org=u.org, code=data.code, version=data.version, data=data.model_dump())
    db.add(p)
    db.commit()
    return p.id


@api.post("/packs/{pid}/activate")
def activate(pid: str, u: User = ME, db: Session = DB):
    require(u.role == "admin")
    p = db.query(Pack).filter_by(id=pid, org=u.org).first()
    require(p)
    p.active = True
    db.commit()
    return p.id


@api.post("/retention/{days}")
def retain(days: int, u: User = ME, db: Session = DB):
    require(u.role == "admin" and 1 <= days <= 3650)
    db.get(Org, u.org).days = days
    db.commit()
    return days


@api.get("/analytics")
def metrics(u: User = ME, db: Session = DB):
    require(u.role != "worker")
    ts = scoped(db, u).all()
    ev = (
        db.query(Evidence)
        .filter(Evidence.task.in_([t.id for t in ts]), Evidence.org == u.org)
        .all()
    )
    ms = sum(e.elapsed for e in ev)
    rate = float(os.getenv("LOCAL_HOURLY_INR", "0"))
    waiting = collections.Counter(k for t in ts for k in t.state["pending"])
    times = []
    reviews = []
    asks = 0
    for t in ts:
        start = sub = None
        for e in events(db, t):
            if e.action in ("start", "capture") and not start:
                start = e.created
            if e.action == "submit":
                sub = e.created
                if start:
                    times.append(sub - start)
            if e.action in ("return", "accept") and sub:
                reviews.append(e.created - sub)
                sub = None
            if e.action == "return" or (e.action == "capture" and e.body.get("reason")):
                asks += 1
    avg = lambda x: round(sum(x) / len(x), 2) if x else None
    return {
        "visits": len(ts),
        "accepted": sum(t.status == "Accepted" for t in ts),
        "meanReadiness": avg([t.state["readiness"] for t in ts]),
        "pending": dict(waiting),
        "clarifications": asks,
        "prepareSeconds": avg(times),
        "reviewSeconds": avg(reviews),
        "methods": dict(collections.Counter(e.result["method"] for e in ev)),
        "uploads": len(ev),
        "meanMs": avg([e.elapsed for e in ev]),
        "totalMs": round(ms),
        "localEstimate": round(ms * rate / 3600000, 5) if rate else None,
        "apiSpend": 0,
        "cacheHits": sum(bool(e.body.get("cache")) for t in ts for e in events(db, t)),
    }


@api.get("/export.csv")
def export(u: User = ME, db: Session = DB):
    require(u.role == "admin")
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(["task", "status", "readiness"])
    for t in scoped(db, u):
        w.writerow([t.id, t.status, t.state["readiness"]])
    return Response(f.getvalue(), media_type="text/csv")


app.include_router(api)
