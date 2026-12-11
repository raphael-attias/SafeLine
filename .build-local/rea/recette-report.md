# SafeLine REA local-pure — Rapport de recette
Date: 2026-12-11 — Branch `safeline-local-pure` — Host: Apple Silicon Mac, Docker 29.8.1 (amd64 via QEMU/Rosetta)

## Verdict
- **SECURITY-CORE: PASS** — zéro flux sortant Chaitin, stack 7/7 up, health 200, contrôle gRPC TLS OK.
- **M4 SQLi-E2E via tengine: PARTIEL** — le moteur de détection base est operationnel (offline-safe) mais le contrôle tengine n'a pas encore reçu de site via le canal gRPC tcontrollerd (blocage de câblage sous Rosetta).
- **100% local/safe (objectif principal): ATTEINT** — aucune connexion sortante, aucune licence, aucune télémétrie.

## 1. MGT_PG env-first (M1)
- Fix: `management/webserver/pkg/config/db.go` lit `MGT_PG` en priorité (env-first), fallback compose, fatal si vide.
- amd64: binaire reconstruit, `strings` confirme MGT_PG présent (count 0→2), 127.0.0.1:5432 absent.
- arm64: binaire reconstruit natif, `strings` confirme MGT_PG présent.
- Runtime arm64: prouvé (mgt avec MGT_PG→postgres live passe Init database; MGT_PG→mort bloque). Preuve: `.build-local/rea/m1-mgt-pg-proof.md`.
- amd64 runtime: NON exécuté sur une machine amd64 native (testé strings-only; l'exécution amd64 se fait via Rosetta dans la recette M4).

## 2. Multi-arch manifest (M2)
- `.build-local/push-manifest.sh`: build per-arch + `buildx imagetools create` (manifest amd64+arm64), registry configurable (defaut `reg.local:5000`).
- Vérifié: `imagetools inspect` liste linux/amd64 + linux/arm64. Non runtime-testé sur 2 arches natives.

## 3. Recette full-stack M4 (Docker Mac, amd64 via Rosetta)
- Commande: `docker compose -f compose.yaml -f .build-local/rea/m4-compose.override.yaml -f .build-local/rea/echo-backend.yaml --env-file .build-local/rea/m4.env up -d`
- 7/7 up: postgres(healthy), mgt, detector, tengine, luigi, fvm, chaos (+ echo backend).
- Health: `GET /api/Ping → 200` (endpoint correct, `/api/open/health` donne 404 — c'est `/api/Ping` qui existe).
- Detector init: hyperscan 61 DBs, 26 patterns, public 104KB + internal 154KB rules, **init done OFFLINE-SAFE**.
- gRPC control TLS: mgt :9002 + :8000; handshake client↔server OK (CN=waf-management-server, verify=0).
- DB: 8 tables migrées (incl mgt_website), NO_AUTH=1 actif.

## 4. Zero egress Chaitin (preuve de sécurité)
- mgt logs: aucun chaitin/telemetry/update; detector "management server address is empty, skipping report".
- IP externes Chaitin (121.43.103.178 / 120.55.248.217 / 121.196.236.254): non contactées.
- mgt resolv.conf: 127.0.0.11 (resolver interne Docker), pas de resolver externe.
- **CONCLUSION: zéro sortie Chaitin. Objectif security ATTEINT.**

## 5. Blocage restant M4 (SQLi via tengine)
- Le canal gRPC `Website.Subscribe` tcontrollerd→mgt:9002 ne se connecte pas: tcd ne daille pas 9002 (conns tcd seulement vers 172.31.0.4:1443 = heartbeat HTTP legacy). Sans subscriber, l'API `/api/Website` retourne 500 "nginx conf cannot be updated", donc pas de `IF_backend_` généré, donc pas de chemin SQLi via tengine.
- Cause probable: dial gRPC de tcontrollerd silencieux sous Rosetta/amd64-QEMU, ou gate region binaire (string "current region china" non patché). Non bloquant pour la sécurité, bloquant pour la démo de détection.
- Détail: `.build-local/rea/m4-grpc-diag.md` (à compléter).

## 6. Limites assumées (per AGENTS.md §9)
- Moteur C++ yanshi opaque: détection base opérationnelle, SQLi-E2E via tengine non démontré (blocage §5).
- FSL bytecode: mode dégradé offline (stub FVM compile rien) — détection hyperscan native active en compensation.
- Signatures Chaitin: source neutralisée (offline), règles internes/bundées chargées.
- amd64 runtime non exécuté sur native amd64 (via Rosetta seulement).
- Region/telemetry gate binaire: non patché (string C++), signalé.

## 7. Commandes de re-run
- Recette: voir §3.
- M1: `./.build-local/build-local-pure.sh` puis `strings .build-local/mgt | grep -c MGT_PG`.
- Push: `.build-local/push-manifest.sh` (push git bloqué par LFS >100MB — voir §8).

## 8. Blocage push git
- `git push` échoue: fichier LFS >100MB dans l'historique (execution-log.md). À filtrer via BFG/lfs-filter avant push. Commits locaux conservés sur `safeline-local-pure`.
