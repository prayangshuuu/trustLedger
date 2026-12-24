"""Write a .env for real use: local AI, SQLite and freshly generated secrets."""

import secrets
import sys
from pathlib import Path

from cryptography.fernet import Fernet

ENV = Path(__file__).resolve().parents[2] / ".env"


def main() -> None:
    values = {
        "DATABASE_URL": "sqlite:///./trustledger-mvp.db",
        "REDIS_URL": "",
        "DEMO_MODE": "false",
        "LLM_MODE": "live",
        "LLM_PROVIDER": "auto",
        "SESSION_SECRET": secrets.token_urlsafe(32),
        "STORAGE_ENCRYPTION_KEY": Fernet.generate_key().decode(),
    }
    try:
        with ENV.open("x", encoding="utf-8") as f:
            f.writelines(f"{k}={v}\n" for k, v in values.items())
    except FileExistsError:
        sys.stdout.write(".env already exists; left unchanged\n")
        return
    ENV.chmod(0o600)
    sys.stdout.write("Created .env (see .env.example for every option)\n")


if __name__ == "__main__":
    main()
