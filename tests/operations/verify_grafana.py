"""Verify Grafana authentication, provisioning, and Prometheus datasource access."""

import base64
import json
import sys
from urllib.request import Request, urlopen


def main():
    config = json.load(sys.stdin)
    password = config["services"]["grafana"]["environment"]["GF_SECURITY_ADMIN_PASSWORD"]
    auth = base64.b64encode(f"admin:{password}".encode()).decode()
    endpoint = sys.argv[1]

    def api(path):
        request = Request(endpoint + path, headers={"Authorization": f"Basic {auth}"})
        with urlopen(request, timeout=8) as response:
            return json.load(response)

    datasource = "trippulse-prometheus"
    assert api(f"/api/datasources/uid/{datasource}/health")["status"] == "OK"
    metrics = api(f"/api/datasources/proxy/uid/{datasource}/api/v1/query?query=pg_up")
    assert float(metrics["data"]["result"][0]["value"][1]) == 1
    for uid in ("trippulse-infrastructure", "trippulse-application", "trippulse-pipeline"):
        assert api(f"/api/dashboards/uid/{uid}")["dashboard"]["panels"]
    print("PASS provisioned Grafana dashboards and datasource query")


if __name__ == "__main__":
    main()
