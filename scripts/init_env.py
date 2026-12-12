"""Create an untracked local Compose configuration with independent random credentials."""

import argparse
import base64
import os
import secrets
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-only", action="store_true")
    parser.add_argument("--fixtures", action="store_true")
    args = parser.parse_args()
    config = {
        "TRIPPULSE_DB_PASSWORD": secrets.token_hex(24),
        "TRIPPULSE_READER_PASSWORD": secrets.token_hex(24),
        "TRIPPULSE_AIRFLOW_DB_PASSWORD": secrets.token_hex(24),
        "TRIPPULSE_AIRFLOW_JWT_SECRET": secrets.token_hex(32),
        "TRIPPULSE_AIRFLOW_FERNET_KEY": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
        "TRIPPULSE_HISTORICAL_ONLY": int(args.historical_only),
    }
    if hasattr(os, 'getuid') and os.getuid() != 0:
        config['TRIPPULSE_AIRFLOW_UID'] = os.getuid()
    if args.fixtures:
        config["TRIPPULSE_FIXTURE_DIR"] = "/opt/trippulse/data/fixtures"
    env = Path(".env")
    try:
        with env.open("x", encoding="utf-8") as output:
            output.writelines(f"{key}={value}\n" for key, value in config.items())
    except FileExistsError:
        parser.exit(2, ".env already exists. Keep its values for persistent database volumes.\n")
    Path(".runtime").mkdir(exist_ok=True)
    print("Created local .env and runtime directory.")


if __name__ == "__main__":
    main()
