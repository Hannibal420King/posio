#!/usr/bin/env python3
import fcntl
import os
from pathlib import Path
import secrets
import subprocess
import sys


APP_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = Path(os.environ.get("DATABASE_PATH", APP_ROOT / "db" / "posio.db"))
SECRET_KEY_FILE = Path(
    os.environ.get("SECRET_KEY_FILE", DATABASE_PATH.parent / "django-secret-key")
)


def ensure_secret_key() -> None:
    if os.environ.get("SECRET_KEY") or SECRET_KEY_FILE.exists():
        return

    try:
        descriptor = os.open(
            SECRET_KEY_FILE,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    except FileExistsError:
        return

    with os.fdopen(descriptor, "w", encoding="utf-8") as secret_file:
        secret_file.write(secrets.token_urlsafe(64))
        secret_file.write("\n")


def run_manage(*arguments: str) -> None:
    subprocess.run(
        [sys.executable, "manage.py", *arguments],
        cwd=APP_ROOT,
        check=True,
    )


def bootstrap() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    lock_path = DATABASE_PATH.parent / ".bootstrap.lock"
    with lock_path.open("a", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        ensure_secret_key()
        run_manage("migrate", "--noinput")
        run_manage("createcitiesgame")
        run_manage("createflagsgame")


def execute(*arguments: str) -> None:
    os.execvp(arguments[0], list(arguments))


def main() -> None:
    role = sys.argv[1] if len(sys.argv) > 1 else "web"
    if role == "gateway":
        execute("nginx", "-c", str(APP_ROOT / "vortex" / "nginx.conf"), "-g", "daemon off;")

    if role == "web":
        bootstrap()
        execute(
            "daphne",
            "-b",
            "0.0.0.0",
            "-p",
            "8000",
            "posio.asgi:application",
        )

    if role == "gameloops":
        bootstrap()
        execute(sys.executable, "manage.py", "startgameloops")

    raise SystemExit(f"Unknown Posio service role: {role}")


if __name__ == "__main__":
    main()
