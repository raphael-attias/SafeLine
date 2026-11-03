# Feuille de route — Migration SafeLine local-pure multi-arch (amd64 + arm64)

Découpage en prompts atomiques pour Qwen3.8 / Codex. Chaque prompt est prévu pour ~10-20 min d'exécution max (évite le compactage SSE). Colle chaque prompt dans une session Codex fraîche, vérifie le résultat, passe au suivant.

## Conventions

- Repo SafeLine fork : `~/Projet/REAP/SafeLine` sur le Mac, branche `safeline-local-pure`
- Stack Terraform : `~/homelab-iac/terraform` sur pharos
- LXC 136 lab : `172.16.0.136` sur pygargues (amd64)
- piraph prod : aarch64 bare metal, SafeLine 9.4.3 officiel
- Header PVE : `Authorization: PVEAPIToken=<token_id>=<secret>` (préfixe obligatoire)
- Image cible : `safeline-mgt:local-pure-9.4.3` en multi-arch (amd64 + arm64)

---

## PHASE 0 — Prérequis (5 min, manuel, toi)

### 0.1 Régénère le token Proxmox
- Proxmox UI → Datacenter → Permissions → API Tokens → `pharos-iac@pve!provisioning` → Regenerate
- Update `~/homelab-iac/.env` sur pharos avec le nouveau `PROXMOX_TOKEN_SECRET`
- Test : `ssh pharos 'source ~/homelab-iac/.env; curl -sk -H "Authorization: PVEAPIToken=$PROXMOX_TOKEN_ID=$PROXMOX_TOKEN_SECRET" https://172.16.0.5:8006/api2/json/version'`

### 0.2 Cleanup fichiers secrets sur le Mac
```bash
shred -u /tmp/pve_auth.txt /tmp/pve_auth2.txt /tmp/safeline-tf.env /tmp/safeline-lxc-rootpw.txt 2>/dev/null
rm -rf /tmp/safeline-tfbak /tmp/verify-mgt-* /tmp/verify-official-* /tmp/mgt-rootfs* /tmp/fvm-rootfs /tmp/imgroot*
ls /tmp/pve_* /tmp/safeline-* 2>/dev/null  # doit être vide
```

---

## PHASE 1 — Rebase fork sur v9.4.3 + build multi-arch

### Prompt 1.1 — Rebase fork sur v9.4.3 (10 min)

```
Tu es Codex CLI dans ~/Projet/REAP/SafeLine (branche safeline-local-pure, 5 commits de patches Go + 1 rapport).

Mission : créer une nouvelle branche safeline-local-pure-9.4.3 basée sur le tag v9.4.3 du repo upstream, et vérifier que les 6 patches Go s'y appliquent proprement (cherry-pick).

Étapes :
1. git fetch upstream --tags (upstream = chaitin/SafeLine)
2. git checkout v9.4.3
3. git checkout -b safeline-local-pure-9.4.3
4. Pour chaque commit de patches sur safeline-local-pure, faire : git cherry-pick <sha>
   Commits à cherry-pick (récupère la liste via git log safeline-local-pure --oneline -6)
5. Si un cherry-pick a un conflit, documente précisément les fichiers + lignes en conflit et arrête-toi.
6. Si tout passe : git log --oneline -8 pour confirmer.
7. git push origin safeline-local-pure-9.4.3

Ne touche pas à la branche safeline-local-pure existante (gardée pour archive).
Ne modifie aucun fichier source manuellement — juste cherry-pick.
```

**Vérif** : `git log --oneline -8` sur safeline-local-pure-9.4.3 doit montrer v9.4.3 + 6 commits de patches.

---

### Prompt 1.2 — Build image multi-arch via buildx (15-20 min)

```
Tu es Codex CLI dans ~/Projet/REAP/SafeLine (branche safeline-local-pure-9.4.3).

Mission : builder l'image Docker safeline-mgt:local-pure-9.4.3 en multi-arch (linux/amd64 + linux/arm64) via buildx depuis le Mac.

Prérequis :
- Le build script existe à .build-local/runtime/build-amd64-mgt.sh (cible amd64 via golang:1.25.14 container).
- Le Mac est arm64, buildx sait faire linux/arm64 natif + linux/amd64 via qemu.

Étapes :
1. Vérifie buildx dispo : docker buildx version
2. Crée un builder multi-arch si pas déjà : docker buildx create --name multiarch --use
3. Adapte .build-local/runtime/build-amd64-mgt.sh pour produire une image Docker (pas juste un binaire) :
   - Le Dockerfile actuel à .build-local/runtime/mgt-image-ctx-*/Dockerfile fait FROM chaitin/safeline-mgt:latest + COPY bin/mgt /app/mgt
   - Vérifie que ce Dockerfile fonctionne pour les 2 arches (FROM chaitin/safeline-mgt:latest doit être multi-arch — vérifie via docker manifest inspect chaitin/safeline-mgt:latest)
4. Build amd64 : docker buildx build --platform linux/amd64 -t safeline-mgt:local-pure-9.4.3-amd64 --load .
5. Build arm64 : docker buildx build --platform linux/arm64 -t safeline-mgt:local-pure-9.4.3-arm64 --load .
6. Vérif : docker images | grep safeline-mgt
7. Test rapide arm64 : docker run --rm --platform linux/arm64 safeline-mgt:local-pure-9.4.3-arm64 /app/mgt --help 2>&1 | head -5 (doit démarrer sans exec format error)
8. Test rapide amd64 : docker run --rm --platform linux/amd64 safeline-mgt:local-pure-9.4.3-amd64 /app/mgt --help 2>&1 | head -5

Si le build arm64 échoue (CGO + libfvm.a stub), capture l'erreur exacte. Le stub C dans .build-local/fvm/ est compilé pour amd64 ; pour arm64 il faut le recompiler avec clang --target=aarch64-linux-gnu (le Mac arm64 peut le faire nativement via Apple clang).

Ne pousse pas les images vers un registry — on reste en local pour l'instant.
```

**Vérif** : `docker images | grep safeline-mgt` doit montrer les 2 tags `-amd64` et `-arm64`, et les 2 `docker run --help` doivent démarrer sans erreur.

---

## PHASE 2 — REA reverse engineering sur arm64 (compatible amd64 déjà fait)

### Prompt 2.1 — Extract binaries from chaitin/safeline-detector-g-arm:9.4.3 (5 min)

```
Tu es Codex CLI. REA + Ghidra 12.2 sont installés (cf .build-local/rea/rea-install-report.md).

Mission : extraire les binaires C++/Rust/Go du détecteur ARM64 officiel pour analyse REA.

Étapes :
1. docker pull chaitin/safeline-detector-g-arm:9.4.3 (image ARM64 officielle Chaitin pour SafeLine)
2. docker create --name extract-arm chaitin/safeline-detector-g-arm:9.4.3
3. mkdir -p ~/Projet/REAP/SafeLine/.build-local/detector-arm-rootfs
4. docker cp extract-arm:/detector ~/Projet/REAP/SafeLine/.build-local/detector-arm-rootfs/detector
5. docker rm extract-arm
6. ls -la ~/Projet/REAP/SafeLine/.build-local/detector-arm-rootfs/detector/
7. Pour chaque binaire (snserver, koopa, libfusion2.so, health-check) :
   file <binary>  # doit confirmer ARM64 aarch64
   strings -a <binary> | grep -ciE 'chaitin|rivers-telemetry|waf-ce'  # count URLs Chaitin

Capture la liste des binaires + taille + type ELF + count URLs Chaitin pour chaque.

Si docker pull échoue (image n'existe pas en 9.4.3 pour arm), teste chaitin/safeline-detector-g-arm:latest et documente la version réelle via docker image inspect.
```

**Vérif** : liste des binaires arm64 + count URLs Chaitin (doit être 0 ou seulement des Go module-path strings, comme pour amd64).

---

### Prompt 2.2 — REA analysis on arm64 binaries (15-20 min)

```
Tu es Codex CLI. REA MCP server + Ghidra 12.2 sont actifs (231 tools mcp__rea__* disponibles).

Mission : analyse REA complète des binaires arm64 extraits dans .build-local/detector-arm-rootfs/detector/.

Étapes (utilise le client mcp_client.py à .build-local/rea/mcp_client.py qui gère les sessions persistantes) :

1. Pour chaque binaire (koopa, snserver, libfusion2.so, health-check) :
   - Lance une session MCP REA via mcp_client.py :
     - open_binary avec path = .build-local/detector-arm-rootfs/detector/<binary>
     - binary_overview (capture nb procédures, nb strings, arch confirmée arm64)
     - search_strings avec pattern "chaitin|waf-ce|rivers-telemetry|http" mode regex case_insensitive
     - search_strings avec pattern "license|activate|subscription|expire|valid.*token" mode regex case_insensitive
   - Sauvegarde le JSON output dans .build-local/rea/<binary>-arm-analysis.json

2. Pour chaque fonction candidate qui référence ces strings, demande procedure_pseudo_code via REA.

3. Cartographie dans .build-local/rea/arm64-reverse-map.md :
   Table `binaire | offset | fonction contenante | type (license/telemetry/update/autre) | URL si outbound | patch proposé`

4. Compare avec la cartographie amd64 (déjà dans .build-local/rea/koopa-analysis.json) :
   - L'arm64 a-t-elle des endpoints Chaitin supplémentaires ?
   - Le gate licence arm64 est-il différent de l'amd64 ?

Si REA timeout sur un binaire (libfusion2.so peut être gros), augmente tool_timeout_sec à 600s dans ~/.codex/config.toml et relance.

Ne tente PAS de patcher les binaires arm64 — juste cartographier pour comparer avec amd64.
```

**Vérif** : fichier `.build-local/rea/arm64-reverse-map.md` créé avec table complète + comparaison amd64 vs arm64.

---

### Prompt 2.3 — Compare amd64 vs arm64 reverse maps (5 min)

```
Tu es Codex CLI. Les analyses REA amd64 et arm64 sont dans .build-local/rea/ :
- koopa-analysis.json (amd64, déjà fait)
- arm64-reverse-map.md (Prompt 2.2)

Mission : produire un document de comparaison qui confirme (ou infirme) que l'arm64 n'a pas d'endpoints Chaitin supplémentaires par rapport à l'amd64.

Étapes :
1. Lis .build-local/rea/arm64-reverse-map.md
2. Lis .build-local/rea/koopa-analysis.json
3. Crée .build-local/rea/multiarch-reverse-comparison.md avec :
   - Table comparative : nb procédures, nb strings, count URLs Chaitin, count license/telemetry hits — pour chaque binaire, amd64 vs arm64
   - Liste des endpoints Chaitin trouvés (doit être 0 pour les deux)
   - Conclusion : arm64 est-elle équivalente à amd64 côté phone-home ?
   - Liste des binaires qui diffèrent (si koopa arm64 a une structure différente, par ex)

Si l'arm64 a des endpoints Chaitin supplémentaires non présents en amd64, documente précisément (offset + URL + fonction contenante) — ces endpoints seront à neutraliser via patch hex sur l'arm64.

Si arm64 = amd64 (zéro endpoint Chaitin sur les deux), conclusion : "Aucun patch binaire nécessaire pour arm64, équivalence avec amd64 confirmée."

Ne modifie aucun binaire — juste documenter.
```

**Vérif** : `.build-local/rea/multiarch-reverse-comparison.md` créé avec conclusion claire.

---

## PHASE 3 — Dry-run sur piraph (gated by Prompt 1.2 + 2.3 OK)

### Prompt 3.1 — Dump prod DB + create dry-run project on piraph (10 min)

```
Tu es Codex CLI sur le Mac. Tu travailles en SSH vers piraph (prod SafeLine 9.4.3 officiel, aarch64 bare metal).

Mission : préparer un dry-run isolé sur piraph pour valider l'image arm64 local-pure SANS toucher à la prod.

Étapes :
1. SSH vers piraph : ssh piraph 'echo OK; uname -m' (doit confirmer aarch64)
2. Dump la DB prod (ne PAS toucher au container prod) :
   ssh piraph 'docker exec safeline-postgres pg_dump -U safeline-ce -Fc safeline-ce' > ~/Projet/REAP/SafeLine/.build-local/piraph-prod-db.dump
   ls -lh ~/Projet/REAP/SafeLine/.build-local/piraph-prod-db.dump
3. Récupère les tokens internes de prod (lecture seule) :
   ssh piraph 'grep -E "MGT_INTERNAL_TOKEN|DETECTOR_MGMT_TOKEN|MGT_GRPC_TOKEN" /opt/safeline/.env' > ~/Projet/REAP/SafeLine/.build-local/piraph-prod-tokens.env
   chmod 600 ~/Projet/REAP/SafeLine/.build-local/piraph-prod-tokens.env
4. Transfert l'image arm64 du Mac vers piraph :
   docker save safeline-mgt:local-pure-9.4.3-arm64 | gzip > /tmp/safeline-mgt-local-pure-arm64.tar.gz
   scp /tmp/safeline-mgt-local-pure-arm64.tar.gz piraph:/tmp/
   ssh piraph 'gunzip -c /tmp/safeline-mgt-local-pure-arm64.tar.gz | docker load && rm /tmp/safeline-mgt-local-pure-arm64.tar.gz && docker images | grep safeline-mgt'
5. Crée un réseau Docker dédié pour le dry-run :
   ssh piraph 'docker network create dryrun-safeline'
6. Démarre un postgres dédié (port 15432, pas 5432) :
   ssh piraph 'docker run -d --name dryrun-pg --network dryrun-safeline \
     -e POSTGRES_USER=safeline-ce -e POSTGRES_PASSWORD=dryrun -e POSTGRES_DB=safeline-ce \
     -p 15432:5432 chaitin/safeline-postgres:15.2'
7. Restore la DB prod dedans :
   scp ~/Projet/REAP/SafeLine/.build-local/piraph-prod-db.dump piraph:/tmp/
   ssh piraph 'docker exec -i dryrun-pg pg_restore -U safeline-ce -d safeline-ce -C < /tmp/piraph-prod-db.dump && rm /tmp/piraph-prod-db.dump'

Ne démarre PAS le mgt arm64 encore — c'est le Prompt 3.2.
Ne touche PAS aux containers prod (safeline-mgt, safeline-detector, etc).
```

**Vérif** : `ssh piraph 'docker ps | grep dryrun'` doit montrer `dryrun-pg` up.

---

### Prompt 3.2 — Start dry-run mgt arm64 + validate it talks to detector (15 min)

```
Tu es Codex CLI sur le Mac. Prérequis : Prompt 3.1 fait (dryrun-pg + dryrun-safeline network + image arm64 chargée + tokens récupérés).

Mission : démarrer un dry-run mgt arm64 sur piraph, connecté à dryrun-pg, et valider qu'il démarre + parle aux composants officiels 9.4.3.

Étapes :
1. Charge les tokens prod :
   source ~/Projet/REAP/SafeLine/.build-local/piraph-prod-tokens.env
2. Démarre le mgt arm64 dry-run (port 19443, ne PAS exposer 9443 qui est prod) :
   ssh piraph 'docker run -d --name dryrun-mgt --platform linux/arm64 --network dryrun-safeline \
     -e MGT_GRPC_TOKEN="$MGT_GRPC_TOKEN" \
     -e MGT_INTERNAL_TOKEN="$MGT_INTERNAL_TOKEN" \
     -e DETECTOR_MGMT_TOKEN="$DETECTOR_MGMT_TOKEN" \
     -e DATABASE_URL="postgres://safeline-ce:dryrun@dryrun-pg:5432/safeline-ce?sslmode=disable" \
     -e MGT_PORT=8000 -e MGT_ROOT=/app \
     -p 19443:1443 \
     -v /opt/dryrun-safeline/mgt-data:/app/data \
     -v /opt/dryrun-safeline/mgt-certs:/resources/management/certs \
     safeline-mgt:local-pure-9.4.3-arm64'
3. Attend 30s + check statut :
   sleep 30
   ssh piraph 'docker ps | grep dryrun-mgt'  # doit être Up
   ssh piraph 'docker logs dryrun-mgt 2>&1 | tail -20'  # vérifie "MGT server ready"
4. Valide /api/Ping :
   ssh piraph 'curl -sk https://localhost:19443/api/Ping'  # doit répondre {"message":"pong"}
5. Capture /proc/net/tcp pour preuve zéro endpoint Chaitin :
   ssh piraph 'docker exec dryrun-mgt cat /proc/net/tcp /proc/net/tcp6' > ~/Projet/REAP/SafeLine/.build-local/runtime/dryrun-mgt-net.txt
   grep -E '121\.43\.103\.178|120\.55\.248\.217|121\.196\.236\.254' ~/Projet/REAP/SafeLine/.build-local/runtime/dryrun-mgt-net.txt || echo "ZÉRO endpoint Chaitin sur dry-run arm64"
6. Vérifie que le mgt dry-run parle bien aux composants officiels 9.4.3 de prod (test gRPC) :
   ssh piraph 'docker logs dryrun-mgt 2>&1 | grep -iE "forbidden|401|unauthorized|access denied"'  # doit être VIDE

Si mgt refuse de démarrer (exec format error → arm64 mal buildé), capture l'erreur exacte.
Si mgt démarre mais "access forbidden" avec detector/tengine → le repo public n'a pas la logique tokens 9.4.3, l'approche local-pure N'EST PAS viable pour piraph.

Ne touche PAS à la prod (containers safeline-* originaux).
```

**Vérif** : `dryrun-mgt` Up + `/api/Ping` 200 + zéro log forbidden/401/unauthorized + zéro endpoint Chaitin dans /proc/net/tcp.

---

### Prompt 3.3 — Test SQLi via dry-run (10 min)

```
Tu es Codex CLI sur le Mac. Prérequis : Prompt 3.2 fait (dryrun-mgt Up + zéro endpoint Chaitin + parle aux composants officiels).

Mission : valider que la détection WAF marche en mode dégradé offline sur l'arm64 dry-run.

Étapes :
1. Crée une app test derrière le WAF dry-run :
   ssh piraph 'docker run -d --name dryrun-test-app --network dryrun-safeline -p 18081:80 --restart unless-stopped mendhak/http-https-echo:latest'
2. ATTENTION : la création de l'app dans la console SafeLine se fait via UI. Pause et instructions :
   echo "=== Console dry-run : https://<piraph-ip>:19443 ==="
   echo "1. Login (récupère creds via : ssh piraph 'docker exec dryrun-mgt resetadmin' — c'est un dry-run, OK de reset)"
   echo "2. Add Application :"
   echo "   - Domain: test.local"
   echo "   - Listen port: 80"
   echo "   - Upstream: http://dryrun-test-app:80"
   echo "   - SSL: disabled"
   echo "3. Active la détection (rules > default rules > enable)"
   echo ""
   echo "Appuie sur ENTRÉE quand c'est fait..."
   read
3. Test 4 payloads SQLi/XSS via tengine dry-run (port 18081) :
   for payload in \
     "1%20UNION%20SELECT%20*%20FROM%20users--" \
     "1%20OR%201%3D1--" \
     "1%3B%20DROP%20TABLE%20users--" \
     "<script>alert(1)</script>"; do
     echo "--- Payload: $payload ---"
     curl -sk -H "Host: test.local" "http://piraph:18081/?id=$payload" -w "\nHTTP %{http_code}\n"
   done
4. Vérifie les logs detect (si dry-run a son propre detector) OU logs mgt :
   ssh piraph 'docker logs dryrun-mgt 2>&1 | grep -iE "blocked|attack|sql|injection|xss|fsl" | tail -20'

Si les 4 payloads renvoient HTTP 403 → détection marche en mode dégradé offline sur arm64.
Si HTTP 200 → détection cassée, l'approche local-pure n'est PAS viable pour piraph (FSL bytecode n'a pas les règles).

Cleanup après test :
   ssh piraph 'docker rm -f dryrun-mgt dryrun-test-app dryrun-pg && docker network rm dryrun-safeline'

Ne PAS cleanup avant d'avoir capturé les résultats.
```

**Vérif** : 4 HTTP codes capturés (403 = détection OK, 200 = détection cassée).

---

## PHASE 4 — Firewall block immédiat (5 min, en parallèle de la Phase 3)

### Prompt 4.1 — iptables egress block sur piraph (5 min)

```
Tu es Codex CLI. Mission : bloquer au firewall les 3 endpoints Chaitin en egress depuis piraph.

Étapes (via SSH vers piraph) :
1. ssh piraph 'iptables -A OUTPUT -d 121.43.103.178 -j DROP'  # rivers-telemetry
2. ssh piraph 'iptables -A OUTPUT -d 120.55.248.217 -j DROP'  # waf-ce upgrade 1
3. ssh piraph 'iptables -A OUTPUT -d 121.196.236.254 -j DROP'  # waf-ce upgrade 2
4. Persist :
   ssh piraph 'apt-get install -y iptables-persistent && netfilter-persistent save'
5. Vérif :
   ssh piraph 'iptables -L OUTPUT -n | grep -E "121\.43\.103\.178|120\.55\.248\.217|121\.196\.236\.254"'
   # doit montrer les 3 règles DROP
6. Vérif prod toujours fonctionnelle :
   ssh piraph 'curl -sk https://localhost:9443/api/Ping'  # doit répondre {"message":"pong"}

Si iptables-persistent échoue (apt-lock, etc.), alternative : écrire les règles dans /etc/rc.local ou un systemd unit.

Ne touche PAS aux containers prod. Juste le firewall host.
```

**Vérif** : `iptables -L OUTPUT -n` montre 3 règles DROP + `curl /api/Ping` prod répond toujours 200.

---

## PHASE 5 — Production migration (gated by Prompt 3.2 + 3.3 OK)

### Decision gate

**Si Prompt 3.2 = OK (dryrun-mgt Up + parle aux composants officiels + zéro endpoint Chaitin) ET Prompt 3.3 = OK (4 SQLi renvoient 403)** → continue Phase 5.

**Sinon** → arrêt ici. L'Option 1 (firewall block Phase 4) devient permanente. L'approche local-pure n'est pas viable pour piraph.

### Prompt 5.1 — Backup prod + planifier fenêtre maintenance (10 min)

```
Tu es Codex CLI sur le Mac. Prérequis : Phase 3 validée (dry-run arm64 OK + SQLi 403).

Mission : backup complet de la prod SafeLine piraph + planifier la fenêtre de maintenance.

Étapes :
1. Backup DB prod (déjà fait en Prompt 3.1, vérifie présent) :
   ls -lh ~/Projet/REAP/SafeLine/.build-local/piraph-prod-db.dump
2. Backup config (volumes + compose + .env) :
   ssh piraph 'tar czf - /opt/safeline' > ~/Projet/REAP/SafeLine/.build-local/piraph-full-backup.tar.gz
   ls -lh ~/Projet/REAP/SafeLine/.build-local/piraph-full-backup.tar.gz
3. Backup liste applications (via console UI, manuel par l'utilisateur) :
   echo "=== Capture manuelle requise ==="
   echo "Va sur https://piraph:9443, login, va dans Applications, capture la liste complète (domaines, ports, upstreams, SSL)."
   echo "Sauvegarde-la dans ~/Projet/REAP/SafeLine/.build-local/piraph-apps-list.txt"
   echo "Appuie sur ENTRÉE quand c'est fait..."
   read
4. Documente la fenêtre de maintenance recommandée :
   echo "Fenêtre de maintenance recommandée : hors heures bureau (ex: 02h-04h UTC un mardi)"
   echo "11 hôtes publics en 502 pendant ~10 min (stop ancien + start nouveau + validate)"
   echo "Rollback : backup .tar.gz + .dump + compose.yaml.bak (étape 5.3)"

Ne touche PAS à la prod encore. Juste backup.
```

**Vérif** : `ls -lh ~/Projet/REAP/SafeLine/.build-local/piraph-*` montre les 3 fichiers (db.dump, full-backup.tar.gz, apps-list.txt).

---

### Prompt 5.2 — Migration prod in-place (15 min)

```
Tu es Codex CLI sur le Mac. Prérequis : Prompt 5.1 fait (backups complets). Fenêtre maintenance active.

Mission : migrer la prod piraph vers safeline-mgt:local-pure-9.4.3-arm64 in-place, en préservant les sites surveillés.

Étapes :
1. Backup compose.yaml actuel :
   ssh piraph 'cp /opt/safeline/compose.yaml /opt/safeline/compose.yaml.bak-pre-migration'
2. Stop SafeLine prod :
   ssh piraph 'cd /opt/safeline && docker compose down'
   ssh piraph 'docker ps | grep safeline'  # doit être vide
3. Patch compose.yaml : remplacer chaitin/safeline-mgt:<tag> par safeline-mgt:local-pure-9.4.3-arm64 :
   ssh piraph 'sed -i "s|chaitin/safeline-mgt:.*|safeline-mgt:local-pure-9.4.3-arm64|g" /opt/safeline/compose.yaml'
   ssh piraph 'grep -A2 "image:.*safeline-mgt" /opt/safeline/compose.yaml'
4. Start nouveau SafeLine (volumes préservés = config apps préservée) :
   ssh piraph 'cd /opt/safeline && docker compose up -d'
   sleep 30
   ssh piraph 'docker compose -f /opt/safeline/compose.yaml ps'  # tous Up
5. Valide /api/Ping :
   ssh piraph 'curl -sk https://localhost:9443/api/Ping'  # doit répondre {"message":"pong"}
6. Valide /api/UpgradeTips :
   ssh piraph 'curl -sk https://localhost:9443/api/UpgradeTips'  # doit répondre {"upgrade_tips":0}
7. Valide zéro endpoint Chaitin au runtime :
   ssh piraph 'docker exec safeline-mgt cat /proc/net/tcp /proc/net/tcp6' > ~/Projet/REAP/SafeLine/.build-local/runtime/piraph-net-AFTER-migration.txt
   grep -E '121\.43\.103\.178|120\.55\.248\.217|121\.196\.236\.254' ~/Projet/REAP/SafeLine/.build-local/runtime/piraph-net-AFTER-migration.txt || echo "ZÉRO endpoint Chaitin après migration — SUCCESS"
8. Test 1 site réel (prends le 1er domaine de piraph-apps-list.txt) :
   curl -sk -H "Host: <domain>" "https://piraph/" -w "\nHTTP %{http_code}\n"  # doit être 200 (pas 502)
9. Test SQLi sur un site réel :
   curl -sk -H "Host: <domain>" "https://piraph/?id=1%20OR%201%3D1--" -w "\nHTTP %{http_code}\n"  # doit être 403

Si étape 5, 6, 7, 8 ou 9 échoue → rollback immédiat (Prompt 5.3).

Ne supprime PAS l'ancienne image chaitin/safeline-mgt encore (gardée pour rollback).
```

**Vérif** : tous les checks ci-dessus passent.

---

### Prompt 5.3 — Rollback si besoin (5 min, seulement si 5.2 échoue)

```
Tu es Codex CLI sur le Mac. La migration Prompt 5.2 a échoué. Rollback immédiat.

Étapes :
1. Stop nouveau SafeLine :
   ssh piraph 'cd /opt/safeline && docker compose down'
2. Restore compose.yaml d'origine :
   ssh piraph 'cp /opt/safeline/compose.yaml.bak-pre-migration /opt/safeline/compose.yaml'
3. Start ancien SafeLine :
   ssh piraph 'cd /opt/safeline && docker compose up -d'
   sleep 30
   ssh piraph 'curl -sk https://localhost:9443/api/Ping'  # doit répondre {"message":"pong"} — prod restaurée
4. Documente l'échec dans ~/Projet/REAP/SafeLine/piraph-migration-failure.md :
   - Étape qui a échoué
   - Erreur exacte (logs)
   - Heure du rollback
5. Si la DB a été modifiée par le nouveau mgt (cas rare), restore aussi la DB :
   scp ~/Projet/REAP/SafeLine/.build-local/piraph-prod-db.dump piraph:/tmp/
   ssh piraph 'docker cp /tmp/piraph-prod-db.dump safeline-postgres:/tmp/ && \
     docker exec safeline-postgres pg_restore -U safeline-ce -d safeline-ce -C < /tmp/piraph-prod-db.dump'

Ne pas tenter de re-migrer — diagnostic d'abord.
```

---

### Prompt 5.4 — Cleanup ancienne image + rapport (5 min, seulement si 5.2 OK)

```
Tu es Codex CLI sur le Mac. La migration Prompt 5.2 a réussi. Cleanup + rapport.

Étapes :
1. Supprime l'ancienne image chaitin/safeline-mgt (PAS les autres services !) :
   ssh piraph 'docker images | grep "chaitin/safeline-mgt"'
   OLD_TAG=$(ssh piraph 'docker images | grep "chaitin/safeline-mgt" | awk "{print \$1\":\"\$2}"' | head -1)
   ssh piraph "docker rmi $OLD_TAG"
2. Vérif images restantes :
   ssh piraph 'docker images | grep -E "safeline"'
   # doit montrer : safeline-mgt:local-pure-9.4.3-arm64 + chaitin/safeline-detector + chaitin/safeline-tengine + etc.
3. Crée piraph-migration-report.md sur le Mac :
   cd ~/Projet/REAP/SafeLine
   cat > piraph-migration-report.md <<EOF
# Migration prod SafeLine → local-pure arm64 sur piraph

Date : $(date -u +%FT%TZ)
Hôte : piraph (aarch64 bare metal)
Ancienne image : chaitin/safeline-mgt:9.4.3
Nouvelle image : safeline-mgt:local-pure-9.4.3-arm64

## Sites surveillés (préservés)
[Voir .build-local/piraph-apps-list.txt]

## Procédure
1. Backup DB : .build-local/piraph-prod-db.dump
2. Backup full : .build-local/piraph-full-backup.tar.gz
3. Stop ancien SafeLine + patch compose + start nouveau
4. Validation : /api/Ping 200, /api/UpgradeTips 200 NoUpgrade, /proc/net/tcp zéro Chaitin
5. Test site réel : 200 OK
6. Test SQLi sur site réel : 403 (bloqué)

## Preuves
- Capture réseau : .build-local/runtime/piraph-net-AFTER-migration.txt
- Multiarch REA comparison : .build-local/rea/multiarch-reverse-comparison.md

## Rollback
- Backup full : .build-local/piraph-full-backup.tar.gz
- compose.yaml.bak-pre-migration sur piraph
- Procédure : Prompt 5.3
EOF
4. Commit + push :
   git add piraph-migration-report.md .build-local/rea/multiarch-reverse-comparison.md
   git commit -m "feat(piraph): prod SafeLine migrated to local-pure arm64 9.4.3 (same sites preserved)

- Image arm64 multi-arch buildée via buildx
- REA reverse comparison amd64 vs arm64 (zéro endpoint Chaitin sur les deux)
- Dry-run validé sur piraph (DB copiée, ports dédiés, tokens prod)
- Migration in-place : 0 downtime data loss, sites préservés via volumes
- Preuve : /proc/net/tcp zero endpoint Chaitin après migration"
   git push origin safeline-local-pure-9.4.3
```

**Vérif** : `git log --oneline -5` sur safeline-local-pure-9.4.3 montre le commit de rapport.

---

## PHASE 6 — Cleanup final (5 min, manuel)

### 6.1 Régénère à nouveau le token Proxmox (le nouveau a pu fuiter pendant le dry-run)
- Proxmox UI → Datacenter → Permissions → API Tokens → Regenerate
- Update `~/homelab-iac/.env`

### 6.2 Cleanup fichiers temporaires
```bash
shred -u /tmp/pve_*.txt /tmp/safeline-tf.env 2>/dev/null
rm -rf /tmp/safeline-tfbak /tmp/verify-* /tmp/mgt-rootfs* /tmp/fvm-rootfs /tmp/imgroot*
rm /tmp/safeline-mgt-local-pure*.tar.gz 2>/dev/null
```

### 6.3 Vérif finale
```bash
ssh piraph 'docker exec safeline-mgt cat /proc/net/tcp /proc/net/tcp6 | grep -E "121\.43\.103\.178|120\.55\.248\.217|121\.196\.236\.254"' || echo "PROD 100% local — ZÉRO appel Chaitin"
ssh piraph 'curl -sk https://localhost:9443/api/Ping'  # {"message":"pong"}
```

---

## Ordre d'exécution recommandé

| Ordre | Prompt | Durée estimée | Bloquant pour la suite ? |
|---|---|---|---|
| 1 | Phase 0 (manuel) | 5 min | Non (parallèle) |
| 2 | Prompt 4.1 firewall block | 5 min | Non (parallèle, atteint objectif immédiat) |
| 3 | Prompt 1.1 rebase 9.4.3 | 10 min | Oui (Phase 1) |
| 4 | Prompt 1.2 build multi-arch | 15-20 min | Oui (Phase 3) |
| 5 | Prompt 2.1 extract arm64 binaries | 5 min | Non (parallèle à Phase 1) |
| 6 | Prompt 2.2 REA arm64 analysis | 15-20 min | Oui (Phase 2) |
| 7 | Prompt 2.3 compare amd64/arm64 | 5 min | Oui (decision gate) |
| 8 | Prompt 3.1 dump DB + dry-run setup | 10 min | Oui (Phase 3) |
| 9 | Prompt 3.2 start dryrun-mgt + validate | 15 min | Oui (decision gate) |
| 10 | Prompt 3.3 test SQLi dry-run | 10 min | Oui (decision gate finale) |
| 11 | **Decision gate** | — | Si < 10/10 OK → arrêt, Option 1 permanente |
| 12 | Prompt 5.1 backup prod + fenêtre | 10 min | Oui (Phase 5) |
| 13 | Prompt 5.2 migration prod in-place | 15 min | Oui (gating Phase 5.3/5.4) |
| 14 | Prompt 5.4 cleanup + rapport | 5 min | Si 5.2 OK |
| 15 | Phase 6 (manuel) | 5 min | Final |

Total si tout passe : ~2h de travail agent + ~30 min manuel = ~2h30.

Si dry-run (Prompt 3.2 ou 3.3) échoue : arrêt à ~1h, on reste sur firewall block Phase 4.
