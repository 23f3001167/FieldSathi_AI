import os
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import (
    JSON,
    Boolean,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.orm import mapped_column as col

load_dotenv()
root = Path(os.getenv("DATA_DIR", "var"))
root.mkdir(exist_ok=True, parents=True)
engine = create_engine(
    os.getenv("DATABASE_URL") or "sqlite:///" + str(root / "field.db"),
    pool_pre_ping=True,
)
from sqlalchemy import event

if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def enable_fk(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")


Session = sessionmaker(engine, expire_on_commit=False)


def uid():
    return uuid.uuid4().hex


class Base(DeclarativeBase):
    pass


class Row:
    id = col(String, primary_key=True, default=uid)
    created = col(Float, default=time.time, nullable=False)


class Org(Row, Base):
    __tablename__ = "org"
    name = col(String, unique=True)
    days = col(Integer, default=30)


class Scoped(Row):
    org = col(ForeignKey("org.id"), index=True, nullable=False)


class User(Scoped, Base):
    __tablename__ = "account"
    name = col(String, unique=True)
    password = col(String)
    role = col(String)
    active = col(Boolean, default=True)


class Login(Scoped, Base):
    __tablename__ = "login"
    user = col(ForeignKey("account.id"))
    digest = col(String, unique=True)
    expires = col(Float)


class Pack(Scoped, Base):
    __tablename__ = "pack"
    code = col(String)
    version = col(Integer)
    data = col(JSON)
    active = col(Boolean, default=False)
    __table_args__ = (UniqueConstraint("org", "code", "version"),)


class Task(Scoped, Base):
    __tablename__ = "task"
    pack = col(ForeignKey("pack.id"))
    worker = col(ForeignKey("account.id"), index=True)
    supervisor = col(ForeignKey("account.id"), index=True)
    title = col(String)
    status = col(String, default="Assigned")
    rev = col(Integer, nullable=False, default=1)
    state = col(JSON, default=dict)
    __mapper_args__ = {"version_id_col": rev}


class Event(Scoped, Base):
    __tablename__ = "event"
    task = col(ForeignKey("task.id"), index=True, nullable=False)
    actor = col(ForeignKey("account.id"))
    action = col(String)
    body = col(JSON)
    client = col(String)
    __table_args__ = (UniqueConstraint("task", "client"),)


class Evidence(Scoped, Base):
    __tablename__ = "evidence"
    task = col(ForeignKey("task.id"), index=True)
    event = col(ForeignKey("event.id"), unique=True)
    field = col(String)
    digest = col(String, index=True)
    mime = col(String)
    size = col(Integer)
    result = col(JSON)
    elapsed = col(Float)
    purged = col(Boolean, default=False)


def session():
    with Session() as db:
        yield db
