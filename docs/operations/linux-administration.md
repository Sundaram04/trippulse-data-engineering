# Linux operations and scheduling

Run on Linux or WSL for /proc, GNU df and ps. Use WSL’s Linux filesystem for private reports if relying on POSIX permissions. Windows-mounted files inherit Windows ACLs. Inspect the system with `df -hT`, `free -h`, `uptime`, `ps -eo pid,stat,comm,%cpu,%mem --sort=-%cpu`, `ss -ltn` and `docker stats --no-stream`. Where journald is available, use `journalctl -k --since -30m` to investigate OOM events.

## Install and remove the schedules

1. From the repository run `mkdir -p logs/health-checks logs/health-reports logs/scripts logs/incidents && chmod 700 logs`.
2. Replace `/srv/trippulse` in the [sample crontab](../../ops/cron/trippulse.cron) and [logrotate rule](../../ops/logrotate/trippulse.conf) with the absolute checkout path. Quote paths containing spaces. Keep the customized logrotate file local if it contains host-specific paths.
3. Confirm cron, flock and logrotate are installed. Test rotation with `logrotate -d -s /absolute/logs/.logrotate.status /absolute/trippulse.conf`. Use the same Linux account that owns the checkout and can use Docker.
4. Install just the four lines and their environment settings with `crontab -e`. Keep unrelated entries. Use `crontab -l` and inspect timestamps after the first scheduled check.
5. Remove those four lines via `crontab -e` to uninstall. Retain history according to local policy.

System/service checks run every five minutes, the combined report runs hourly, and rotation runs daily. The template defines PATH and disables cron mail. If a nondefault Docker context or environment file is required, specify `DOCKER_CONTEXT` or `COMPOSE_ENV_FILES` in the crontab. For a custom `TRIPPULSE_LOG_DIR`, update cron lock, logrotate and state paths together.
