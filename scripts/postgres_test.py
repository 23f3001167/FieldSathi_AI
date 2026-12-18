"""Create and stop a private loopback cluster. Never uses an existing database."""

from pathlib import Path
import secrets, os, subprocess, sys, tempfile

binpath = Path(os.getenv("PG_BIN", "C:/Program Files/PostgreSQL/18/bin"))


def main():
    root = Path("var").resolve()
    root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        data = Path(tmp) / "cluster"
        pw = secrets.token_hex(32)
        key = Path(tmp) / "init.txt"
        key.write_text(pw)
        subprocess.run(
            [
                binpath / "initdb.exe",
                "-D",
                data,
                "-U",
                "field",
                "--auth=scram-sha-256",
                "--encoding=UTF8",
                "--locale=C",
                "--pwfile",
                key,
            ],
            check=True,
        )
        key.unlink()
        ctl = [binpath / "pg_ctl.exe", "-D", data]
        subprocess.run(
            [
                *ctl,
                "-l",
                str(Path(tmp) / "postgres.log"),
                "-o",
                "-p 55479 -h 127.0.0.1",
                "-w",
                "start",
            ],
            check=True,
        )
        try:
            url = "postgresql+psycopg://field:" + pw + "@127.0.0.1:55479/postgres"
            env = dict(os.environ, DATABASE_URL=url, ISOLATED_TEST_DB=url)
            for cmd in [
                ["alembic", "upgrade", "head"],
                ["alembic", "check"],
                ["pytest", "backend/tests", "-q", "--tb=short"],
            ]:
                subprocess.run([sys.executable, "-m", *cmd], env=env, check=True)
        finally:
            subprocess.run([*ctl, "-m", "fast", "-w", "stop"], check=True)


if __name__ == "__main__":
    main()
