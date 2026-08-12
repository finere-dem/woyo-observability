# Woyo — Observabilite & IA-Ops

Configuration source-of-truth de la stack d'observabilite de Woyo
(Prometheus, Grafana, Loki, Promtail, Tempo, Alertmanager), deployee sur
un VPS staging (`<VPS_IP>`, `/opt/woyo/observability/`).

Fil rouge : backend Woyo (Spring Boot + PostgreSQL), meme methode que le
dossier pratique "Observabilite & IA-Ops" (FINERE SOFT, Juillet 2026).

## Structure

```
prometheus/          scrape config + regles d'alerte
loki/                 stockage logs (filesystem, retention 7j)
promtail/             collecte des logs Docker, parse JSON, labels level/service
tempo/                stockage traces (local)
alertmanager/         routage des alertes vers Slack (module 7)
grafana/provisioning/ datasources (Prometheus/Loki/Tempo) + dashboards en code
docker-compose.full-reference.yml   copie du docker-compose.yml complet du VPS
                                     (app Woyo + observabilite partagent le
                                     meme reseau Docker et le meme fichier)
```

## Deploiement

Ces fichiers sont copies tels quels dans `/opt/woyo/observability/` sur le
VPS. Le `docker-compose.yml` reel du VPS (qui fait aussi tourner l'app Woyo)
inclut les services observabilite avec les memes chemins de volumes que
ci-dessus — voir `docker-compose.full-reference.yml` pour la definition
complete des services.

Grafana : `https://grafana.<domaine-prive>` (identifiants prives,
voir gestionnaire de mots de passe).

## Etat des modules

- [x] Module 1 — Environnement Docker Compose
- [x] Module 2 — Logs JSON structures (`correlation_id`, `user_id`)
- [x] Module 3 — Metriques Actuator + Micrometer + Prometheus (+ metriques metier)
- [x] Module 4 — Dashboard Grafana provisionne en code (`Woyo - Golden Signals`)
- [ ] Module 5 — Loki / LogQL (config faite au module 1, requetes validees au module 2)
- [x] Module 6 — Traces OpenTelemetry + Tempo (agent javaagent, lien logs -> traces via trace_id)
- [x] Module 7 — Alerting Prometheus + Alertmanager + SLO (Slack, teste de bout en bout)
- [x] Module 8 — Annotation Grafana a chaque deploiement CI/CD (`ci/annotation-step.yml`)
- [x] Module 9 — IA-Ops (serveur MCP lecture seule, `mcp-obs/`)

## Module 9 — IA-Ops

Serveur MCP minimal (`mcp-obs/server.py`), lecture seule, qui interroge
Prometheus/Loki/Tempo via le proxy Grafana (compte de service role
**Viewer**, jamais admin). Tools : `promql`, `promql_range`, `logql`,
`firing_alerts`, `trace`.

```
cd mcp-obs
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # ou .venv/bin/pip sous Linux/macOS

claude mcp add woyo-obs \
  -e GRAFANA_URL="https://<votre-grafana>" \
  -e GRAFANA_TOKEN="<token du compte de service Viewer>" \
  -- .venv/Scripts/python.exe server.py
```

`CLAUDE.md` (dans `mcp-obs/`) donne a l'IA le contexte : noms de metriques
metier, labels, schema des logs, regles d'alerte — et la regle "lecture
seule, toujours proposer avant d'agir".

## Module 8 — CI/CD observabilite

Le pipeline de deploiement staging (repo MaliTrans) poste une annotation
Grafana a chaque deploiement reussi, via un compte de service dedie role
**Editor** (`GRAFANA_ANNOTATION_TOKEN`, distinct du compte Viewer du Module
9). Ca permet de voir directement sur les dashboards quand un deploiement a
eu lieu, pour corroler avec un pic d'erreurs ou de latence. Voir
`ci/annotation-step.yml` pour l'extrait de workflow et le piege
d'echappement rencontre (curl inline vs printf + fichier).

Note d'historique : les modules 1 a 4 ont ete construits directement sur le
VPS avant la creation de ce depot — ils sont donc regroupes dans le premier
commit/tag plutot que d'avoir un tag par module comme le recommande le
dossier. A partir du module 5, chaque module recoit son propre commit+tag.
