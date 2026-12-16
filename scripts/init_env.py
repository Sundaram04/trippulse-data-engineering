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
    parser.add_argument("--add-monitoring", action="store_true",
                        help="add the Grafana password to an existing .env")
    args = parser.parse_args()
    env = Path(".env")
    grafana_password = secrets.token_hex(24)
    if args.add_monitoring:
        if not env.is_file():
            parser.exit(2, "No .env exists. Run initial setup first.\n")
        with env.open("r+", encoding="utf-8") as output:
            content = output.read()
            if any(line.removeprefix("export ").partition("=")[0].strip()
                   == "TRIPPULSE_GRAFANA_ADMIN_PASSWORD" for line in content.splitlines()):
                parser.exit(2, "Grafana password already configured. Keep it with the Grafana volume.\n")
            output.write(f"\nTRIPPULSE_GRAFANA_ADMIN_PASSWORD={grafana_password}\n")
        print("Added a local Grafana credential to .env.")
        return
    config = {
        "TRIPPULSE_DB_PASSWORD": secrets.token_hex(24),
        "TRIPPULSE_READER_PASSWORD": secrets.token_hex(24),
        "TRIPPULSE_AIRFLOW_DB_PASSWORD": secrets.token_hex(24),
        "TRIPPULSE_AIRFLOW_JWT_SECRET": secrets.token_hex(32),
        "TRIPPULSE_AIRFLOW_FERNET_KEY": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
        "TRIPPULSE_GRAFANA_ADMIN_PASSWORD": grafana_password,
        "TRIPPULSE_HISTORICAL_ONLY": int(args.historical_only),
    }
    if hasattr(os, 'getuid') and os.getuid() != 0:
        config['TRIPPULSE_AIRFLOW_UID'] = os.getuid()
    if args.fixtures:
        config["TRIPPULSE_FIXTURE_DIR"] = "/opt/trippulse/data/fixtures"
    try:
        fd = os.open(env, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            output.writelines(f"{key}={value}\n" for key, value in config.items())
    except FileExistsError:
        parser.exit(2, ".env already exists. Keep its values for persistent database volumes.\n")
    Path(".runtime").mkdir(exist_ok=True)
    print("Created local .env and runtime directory.")


if __name__ == "__main__":
    main()
