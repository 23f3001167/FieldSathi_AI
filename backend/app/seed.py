import os
from pathlib import Path

from .auth import hashpw
from .db import Org, Pack, Session, Task, User
from .graph import Spec, assess


def seed(db, name="Synergyy Demo", prefix=""):
    if db.query(Org).filter_by(name=name).first():
        return
    pw = os.environ["DEMO_PASSWORD"]
    if os.getenv("DEMO") != "true" or len(pw) < 12:
        raise ValueError("Development only")
    o = Org(name=name)
    db.add(o)
    db.flush()
    users = [
        User(org=o.id, name=prefix + r, role=r, password=hashpw.hash(pw))
        for r in ("worker", "supervisor", "admin")
    ]
    pack = Spec.model_validate_json(
        Path("taskpacks/demo/solar.json").read_text(encoding="utf8")
    )
    p = Pack(
        org=o.id,
        code=pack.code,
        version=pack.version,
        data=pack.model_dump(),
        active=True,
    )
    db.add_all(users + [p])
    db.flush()
    db.add(
        Task(
            org=o.id,
            worker=users[0].id,
            supervisor=users[1].id,
            title="Solar visit • SI-01 (synthetic)",
            pack=p.id,
            state=assess(p.data, []),
        )
    )
    db.commit()


if __name__ == "__main__":
    with Session() as db:
        seed(db)
