# INC-004 · High disk utilization

**Scenario and cause.** Create a 6 MiB file in a disposable 8 MiB tmpfs to cross a local warning threshold. This demonstrates the Bash disk alert without affecting a real host filesystem.

```bash
docker run --rm --network none --tmpfs /mnt/lab:size=8m --entrypoint bash \
  -v "$PWD:/repo:ro" -w /repo postgres:17.9-bookworm -ec '
  export TRIPPULSE_LOG_DIR=/tmp/disk-lab TRIPPULSE_DISK_WARN=60 TRIPPULSE_DISK_CRIT=90
  bash scripts/monitoring/disk_monitor.sh /mnt/lab
  dd if=/dev/zero of=/mnt/lab/test.bin bs=1M count=6 status=none
  status=0
  bash scripts/monitoring/disk_monitor.sh /mnt/lab || status=$?
  test "$status" = 1
  df -h /mnt/lab
  du -ah /mnt/lab
  rm /mnt/lab/test.bin
  bash scripts/monitoring/disk_monitor.sh /mnt/lab
  '
```

Expect OK → WARN at about 75% → OK after removing the named file. The Prometheus filesystem rule excludes tmpfs. Its threshold and hold are tested separately in `monitoring/prometheus/alerts.test.yml`. Prevent production pressure by tracking growing paths, setting retention and alerting before exhausting writable volumes.
