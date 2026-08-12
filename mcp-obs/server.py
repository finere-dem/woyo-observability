"""Serveur MCP minimal, LECTURE SEULE, pour observer la stack Woyo
(Observabilite - Module 9). Interroge Prometheus/Loki/Tempo via le proxy
Grafana (compte de service role Viewer), sans jamais exposer les ports
internes de la stack.

Remarque ce qui N'EXISTE PAS : aucun tool restart, scale ou delete. Le
perimetre de l'IA se decide ICI, dans le code du serveur MCP.
"""
import os
import time

import httpx
from mcp.server.mcpserver import MCPServer

GRAFANA_URL = os.environ["GRAFANA_URL"].rstrip("/")
GRAFANA_TOKEN = os.environ["GRAFANA_TOKEN"]

HEADERS = {"Authorization": f"Bearer {GRAFANA_TOKEN}"}

mcp = MCPServer("woyo-obs")


def _proxy(datasource_uid: str, path: str, params: dict) -> str:
    url = f"{GRAFANA_URL}/api/datasources/proxy/uid/{datasource_uid}/{path}"
    r = httpx.get(url, headers=HEADERS, params=params, timeout=15.0)
    return r.text


@mcp.tool()
def promql(query: str) -> str:
    """Execute une requete PromQL instantanee sur Prometheus (metriques Woyo)."""
    return _proxy("prometheus", "api/v1/query", {"query": query})


@mcp.tool()
def promql_range(query: str, minutes: int = 15) -> str:
    """Requete PromQL sur les N dernieres minutes (pas 30s)."""
    end = time.time()
    start = end - minutes * 60
    return _proxy(
        "prometheus",
        "api/v1/query_range",
        {"query": query, "start": start, "end": end, "step": "30s"},
    )


@mcp.tool()
def logql(query: str, minutes: int = 15, limit: int = 50) -> str:
    """Cherche dans les logs Loki (LogQL) sur les N dernieres minutes.
    Exemple : {service="woyo-api", level="ERROR"} | json"""
    end = int(time.time() * 1e9)
    start = int(end - minutes * 60 * 1e9)
    return _proxy(
        "loki",
        "loki/api/v1/query_range",
        {"query": query, "start": start, "end": end, "limit": limit},
    )


@mcp.tool()
def firing_alerts() -> str:
    """Liste les alertes Prometheus actuellement actives (firing ou pending)."""
    return _proxy("prometheus", "api/v1/alerts", {})


@mcp.tool()
def trace(trace_id: str) -> str:
    """Recupere une trace Tempo complete par son trace_id (trouve dans un log)."""
    url = f"{GRAFANA_URL}/api/datasources/proxy/uid/tempo/api/traces/{trace_id}"
    r = httpx.get(url, headers=HEADERS, timeout=15.0)
    return r.text


if __name__ == "__main__":
    mcp.run()
