"""Explicit maintenance job for expired originals. Does not erase the audit trail."""

import sys
import time

from .db import Event, Evidence, Org, Session, Task, root


def expire(db, apply=False):
    count = 0
    for org in db.query(Org):
        for t in db.query(Task).filter_by(org=org.id, status="Accepted"):
            decision = db.query(Event).filter_by(task=t.id, action="accept").first()
            if not decision or decision.created + org.days * 86400 > time.time():
                continue
            for e in db.query(Evidence).filter_by(task=t.id, purged=False):
                count += 1
                if apply:
                    (root / e.id).unlink(missing_ok=True)
                    e.purged = True
    if apply:
        db.commit()
    return count


if __name__ == "__main__":
    with Session() as db:
        print("Expired originals:", expire(db, "--apply" in sys.argv))
