"""Preseed the local Airflow admin password before Airflow can print one."""

import json
import os
import secrets
import tempfile
from pathlib import Path


def prepare_password() -> None:
    target = Path(os.environ["AIRFLOW__CORE__SIMPLE_AUTH_MANAGER_PASSWORDS_FILE"])
    if target.exists():
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                     prefix=".airflow-admin-", delete=False) as output:
        temporary = Path(output.name)
        try:
            json.dump({"admin": secrets.token_urlsafe(32)}, output)
            output.write("\n")
            output.flush()
            try:
                os.link(temporary, target)
            except FileExistsError:
                pass
        finally:
            temporary.unlink()


if __name__ == "__main__":
    prepare_password()
    os.execvp("airflow", ["airflow", "standalone"])
