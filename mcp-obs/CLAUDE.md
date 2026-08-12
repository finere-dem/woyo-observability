# Contexte — Observabilite Woyo (serveur MCP `woyo-obs`)

Serveur MCP en **lecture seule**. Aucun tool restart/scale/delete n'existe
dans `server.py` — le perimetre se decide dans le code, pas ici.

## Services

- `woyo-api` : backend Spring Boot Woyo (Java 17). Deux instances :
  `env="prod"` et `env="staging"`, meme service name, distinguees par le
  label `env`.

## Metriques cles (Prometheus, via le tool `promql`/`promql_range`)

- `http_server_requests_seconds_count{status=~"5.."}` — erreurs 5xx
- `http_server_requests_seconds_bucket` — latence (histogram_quantile)
- `jvm_memory_used_bytes{area="heap"}` / `jvm_memory_max_bytes{area="heap"}` — heap JVM
- `hikaricp_connections_active` / `hikaricp_connections_max` — pool DB
- `woyo_rides_created_total` — metier : courses creees (counter)
- `woyo_ride_assignment_duration_seconds` — metier : duree d'attribution (histogram)
- `up{job=~"woyo.*"}` — cible up/down

Labels systematiques : `service="woyo-api"`, `env="prod"|"staging"`.

## Logs (Loki, via le tool `logql`)

Schema JSON (Module 2) : `@timestamp`, `message`, `log.level`,
`log.logger`, `service.name`, `service.env`, plus MDC :
`correlation_id` (toujours present), `trace_id`/`span_id` (injectes par
l'agent OTel), `user_id` (si authentifie).

Labels Loki indexes : `service`, `level`, `container`.

Requetes utiles :
- `{service="woyo-api", level="ERROR"} | json`
- `{service="woyo-api"} | json | correlation_id="<id>"` — suivre une requete
- `{service="woyo-api"} | json | trace_id="<id>"` — lien avec une trace Tempo

## Traces (Tempo, via le tool `trace`)

Le `trace_id` d'un log identifie une trace complete (controller -> service
-> requete SQL) recuperable via `trace(trace_id)`.

## Alertes (via le tool `firing_alerts`)

Regles actives (voir `../prometheus/alerts.yml`) :
- `HighErrorRate` (severity=critical) — 5xx > 5% sur 5 min
- `HighLatencyP95` (severity=warning) — p95 > 500ms sur 10 min
- `JvmHeapHigh` (severity=critical) — heap > 90% sur 5 min
- `TargetDown` (severity=critical) — cible injoignable 2 min

Routees vers Slack `#all-woyo-alerts`.

## Regles pour l'IA

- **Lecture seule.** Ne jamais suggerer de redemarrer/scaler quoi que ce
  soit directement — proposer un diagnostic et une recommandation, l'humain
  valide et agit.
- Toujours croiser au moins 2 signaux (ex: alerte + logs, ou metrique +
  trace) avant de conclure sur une cause probable.
- Distinguer `env="prod"` de `env="staging"` dans tout diagnostic — ne
  jamais les confondre dans une recommandation.
