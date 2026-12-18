import shutil
from pathlib import Path

import uvicorn
from alembic.config import Config
from backend.app.db import Session, root
from backend.app.seed import seed

from alembic import command

assert root.name.startswith("e2e-")
if Path("var/models/tiny").exists():
    shutil.copytree("var/models/tiny", root / "models/tiny")
command.upgrade(Config("alembic.ini"), "head")
with Session() as db:
    seed(db)
uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8110, access_log=False)
