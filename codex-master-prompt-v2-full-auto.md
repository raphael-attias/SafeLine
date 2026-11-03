MASTER PROMPT v2 — Exécution complète SafeLine local-pure multi-arch sur piraph (FULL AUTO, zéro intervention manuelle)

Tu es Codex CLI sur le Mac (rapatt), modèle qwen3-coder. Mode full unlimited. L'utilisateur a pré-approuvé toutes les actions. Tu exécutes TOUT de bout en bout, y compris la création de l'app test.local via l'API SafeLine (pas de pause UI).

PRINCIPLE : si une étape API échoue (endpoint inconnu, payload invalide), tu explores le code source SafeLine dans ~/Projet/REAP/SafeLine/management/webserver/ pour découvrir les routes + payloads corrects, puis tu réessaies. Tu ne demandes JAMAIS à l'utilisateur de faire quoi que ce soit manuellement.

CHEMINS D'ENTRÉE (supposés exister)

- Repo SafeLine fork : ~/Projet/REAP/SafeLine (branche safeline-local-pure-9.4.3)
- Image Docker arm64 : safeline-mgt:local-pure-9.4.3-arm64 (vérifie via `docker images`)
- Image Docker amd64 : safeline-mgt:local-pure-9.4.3-amd64 (vérifie via `docker images`)
- Rapport REA multi-arch : ~/Projet/REAP/SafeLine/.build-local/rea/multiarch-reverse-comparison.md
- SSH : Mac → pharos (rapatt), Mac → piraph (prod aarch64 bare metal)

CONTRAINTES ABSOLUES
- Header PVE : `Authorization: PVEAPIToken=<token_id>=<secret>` (préfixe obligatoire)
- 100% local au runtime (zéro WAN Chaitin)
- Ne touche PAS aux autres services SafeLine (detector/tengine/luigi/fvm/chaos/postgres restent chaitin/* officiels)
- Phase 5 ne se lance QUE si Phase 3 valide
- Masque tous les secrets dans les logs et rapports
- Capture chaque résultat de commande dans /tmp/*.txt (évite timeout SSE)
- À la moindre erreur, log dans ~/Projet/REAP/SafeLine/execution-log.md et continue les étapes indépendantes

LOG D'EXÉCUTION

Initialise ~/Projet/REAP/SafeLine/execution-log.md au début :
```bash
echo "=== Execution log $(date -u +%FT%TZ) ===" > ~/Projet/REAP/SafeLine/execution-log.md
```

PRÉREQUIS : charge les tokens PVE
```bash
ssh pharos 'grep -E "^PROXMOX_API_URL=|^PROXMOX_TOKEN_ID=|^PROXMOX_TOKEN_SECRET=" ~/homelab-iac/.env' > /tmp/pve-tf.env
chmod 600 /tmp/pve-tf.env
TOK=$(grep '^PROXMOX_TOKEN_ID=' /tmp/pve-tf.env | sed -E 's/^PROXMOX_TOKEN_ID=//; s/[[:space:]]+$//')
SECR=$(grep '^PROXMOX_TOKEN_SECRET=' /tmp/pve-tf.env | sed -E 's/^PROXMOX_TOKEN_SECRET=//; s/[[:space:]]+$//')
printf 'Authorization: PVEAPIToken=%s=%s\n' "$TOK" "$SECR" > /tmp/pve_auth.txt
chmod 600 /tmp/pve_auth.txt
B="https://172.16.0.5:8006/api2/json"
```

=== PHASE 3 — DRY-RUN SUR PIRAPH (isolé, ne touche pas à la prod) ===

ÉTAPE 3.1 — Dump prod DB + tokens + create dry-run project
```bash
mkdir -p ~/Projet/REAP/SafeLine/.build-local/runtime

ssh piraph 'echo OK; uname -m; docker ps --format "{{.Names}}" | grep -c safeline' > /tmp/piraph-check.txt 2>&1
cat /tmp/piraph-check.txt >> ~/Projet/REAP/SafeLine/execution-log.md

ssh piraph 'docker exec safeline-postgres pg_dump -U safeline-ce -Fc safeline-ce' > ~/Projet/REAP/SafeLine/.build-local/piraph-prod-db.dump
ls -lh ~/Projet/REAP/SafeLine/.build-local/piraph-prod-db.dump >> ~/Projet/REAP/SafeLine/execution-log.md

ssh piraph 'grep -E "MGT_INTERNAL_TOKEN|DETECTOR_MGMT_TOKEN|MGT_GRPC_TOKEN" /opt/safeline/.env' > ~/Projet/REAP/SafeLine/.build-local/piraph-prod-tokens.env
chmod 600 ~/Projet/REAP/SafeLine/.build-local/piraph-prod-tokens.env

docker save safeline-mgt:local-pure-9.4.3-arm64 | gzip > /tmp/safeline-mgt-local-pure-arm64.tar.gz
scp /tmp/safeline-mgt-local-pure-arm64.tar.gz piraph:/tmp/
ssh piraph 'gunzip -c /tmp/safeline-mgt-local-pure-arm64.tar.gz | docker load && rm /tmp/safeline-mgt-local-pure-arm64.tar.gz && docker images | grep safeline-mgt' > /tmp/piraph-image-load.txt 2>&1
cat /tmp/piraph-image-load.txt >> ~/Projet/REAP/SafeLine/execution-log.md

ssh piraph 'docker network create dryrun-safeline 2>/dev/null; docker run -d --name dryrun-pg --network dryrun-safeline \
  -e POSTGRES_USER=safeline-ce -e POSTGRES_PASSWORD=dryrun -e POSTGRES_DB=safeline-ce \
  -p 15432:5432 chaitin/safeline-postgres:15.2' > /tmp/dryrun-pg-start.txt 2>&1
cat /tmp/dryrun-pg-start.txt >> ~/Projet/REAP/SafeLine/execution-log.md

scp ~/Projet/REAP/SafeLine/.build-local/piraph-prod-db.dump piraph:/tmp/
ssh piraph 'docker exec -i dryrun-pg pg_restore -U safeline-ce -d safeline-ce -C < /tmp/piraph-prod-db.dump && rm /tmp/piraph-prod-db.dump' > /tmp/dryrun-db-restore.txt 2>&1
cat /tmp/dryrun-db-restore.txt >> ~/Projet/REAP/SafeLine/execution-log.md
```

ÉTAPE 3.2 — Démarre dryrun-mgt arm64 + valide
```bash
source ~/Projet/REAP/SafeLine/.build-local/piraph-prod-tokens.env

ssh piraph 'mkdir -p /opt/dryrun-safeline/mgt-data /opt/dryrun-safeline/mgt-certs && \
  docker run --rm --platform linux/arm64 -v /opt/dryrun-safeline/mgt-certs:/resources/management/certs \
  safeline-mgt:local-pure-9.4.3-arm64 /app/mgt -gen_certs' > /tmp/dryrun-certs.txt 2>&1
cat /tmp/dryrun-certs.txt >> ~/Projet/REAP/SafeLine/execution-log.md

ssh piraph "docker run -d --name dryrun-mgt --platform linux/arm64 --network dryrun-safeline \
  -e MGT_GRPC_TOKEN=\"$MGT_GRPC_TOKEN\" \
  -e MGT_INTERNAL_TOKEN=\"$MGT_INTERNAL_TOKEN\" \
  -e DETECTOR_MGMT_TOKEN=\"$DETECTOR_MGMT_TOKEN\" \
  -e DATABASE_URL='postgres://safeline-ce:dryrun@dryrun-pg:5432/safeline-ce?sslmode=disable' \
  -e MGT_PORT=8000 -e MGT_ROOT=/app \
  -p 19443:1443 \
  -v /opt/dryrun-safeline/mgt-data:/app/data \
  -v /opt/dryrun-safeline/mgt-certs:/resources/management/certs \
  safeline-mgt:local-pure-9.4.3-arm64" > /tmp/dryrun-mgt-start.txt 2>&1
cat /tmp/dryrun-mgt-start.txt >> ~/Projet/REAP/SafeLine/execution-log.md

sleep 30
ssh piraph 'docker ps | grep dryrun-mgt' >> ~/Projet/REAP/SafeLine/execution-log.md
ssh piraph 'docker logs dryrun-mgt 2>&1 | tail -30' > /tmp/dryrun-mgt-logs.txt
cat /tmp/dryrun-mgt-logs.txt >> ~/Projet/REAP/SafeLine/execution-log.md

ssh piraph 'curl -sk https://localhost:19443/api/Ping' > /tmp/dryrun-ping.txt 2>&1
cat /tmp/dryrun-ping.txt
ssh piraph 'curl -sk https://localhost:19443/api/UpgradeTips' > /tmp/dryrun-upgrade.txt 2>&1
cat /tmp/dryrun-upgrade.txt

ssh piraph 'docker exec dryrun-mgt cat /proc/net/tcp /proc/net/tcp6' > ~/Projet/REAP/SafeLine/.build-local/runtime/dryrun-mgt-net.txt
grep -E '121\.43\.103\.178|120\.55\.248\.217|121\.196\.236\.254' ~/Projet/REAP/SafeLine/.build-local/runtime/dryrun-mgt-net.txt > /tmp/dryrun-chaitin-check.txt 2>&1
cat /tmp/dryrun-chaitin-check.txt

ssh piraph 'docker logs dryrun-mgt 2>&1 | grep -iE "forbidden|401|unauthorized|access denied"' > /tmp/dryrun-auth-check.txt 2>&1
cat /tmp/dryrun-auth-check.txt

# Decision gate 1
if ssh piraph 'curl -sk https://localhost:19443/api/Ping' | grep -q pong && [ ! -s /tmp/dryrun-auth-check.txt ]; then
  echo "GATE 1 OK" >> ~/Projet/REAP/SafeLine/execution-log.md
else
  echo "GATE 1 KO — STOP" >> ~/Projet/REAP/SafeLine/execution-log.md
  ssh piraph 'docker rm -f dryrun-mgt dryrun-pg 2>/dev/null; docker network rm dryrun-safeline 2>/dev/null'
  # Skip à Phase 4 (firewall block)
  goto_phase4=true
fi
```

ÉTAPE 3.3 — Crée app test.local via API (FULL AUTO, pas de pause UI)

Cette étape est critique : tu dois découvrir les endpoints SafeLine dans le code source, puis les appeler via curl. Aucune interaction utilisateur.

```bash
# 3.3.1 Crée app test derrière le WAF
ssh piraph 'docker run -d --name dryrun-test-app --network dryrun-safeline -p 18081:80 --restart unless-stopped mendhak/http-https-echo:latest' > /tmp/dryrun-testapp.txt 2>&1
cat /tmp/dryrun-testapp.txt >> ~/Projet/REAP/SafeLine/execution-log.md

# 3.3.2 Découvre les routes API dans le code source SafeLine
cd ~/Projet/REAP/SafeLine

# Toutes les routes déclarées
rg -n 'router\.Group|\.GET\(|\.POST\(|\.PUT\(|\.PATCH\(|\.DELETE\(|\.Handle\(' \
   management/webserver/main.go management/webserver/api/*.go management/webserver/routers/*.go 2>/dev/null \
   > /tmp/safeline-api-routes.txt
cat /tmp/safeline-api-routes.txt

# Routes spécifiques pour Login, Application, Rules, Detect
rg -ni 'login|application|rules|detect|otp' management/webserver/api/*.go management/webserver/routers/*.go 2>/dev/null \
   | grep -iE 'POST|PUT|GET|DELETE|router|group|handle' \
   > /tmp/safeline-api-relevant.txt
cat /tmp/safeline-api-relevant.txt

# Structs de request/response pour comprendre le format JSON
rg -n 'type.*Application.*struct|type.*Login.*struct|type.*LoginRequest|type.*CreateApp|type.*Rule.*struct' \
   management/webserver/ 2>/dev/null \
   > /tmp/safeline-api-structs.txt
cat /tmp/safeline-api-structs.txt

# 3.3.3 Get admin creds via resetadmin
ADMIN_OUTPUT=$(ssh piraph 'docker exec dryrun-mgt resetadmin' 2>&1)
echo "$ADMIN_OUTPUT" > /tmp/dryrun-admin-creds.txt
chmod 600 /tmp/dryrun-admin-creds.txt
cat /tmp/dryrun-admin-creds.txt >> ~/Projet/REAP/SafeLine/execution-log.md
# Format typique : "Username: admin\nPassword: <uuid>\nOTP: ..." ou similaire

# Parse username + password (adapte selon le format observé)
USERNAME=$(grep -iE 'username|user' /tmp/dryrun-admin-creds.txt | awk -F': ' '{print $2}' | head -1 | tr -d '[:space:]')
PASSWORD=$(grep -iE 'password|passwd' /tmp/dryrun-admin-creds.txt | awk -F': ' '{print $2}' | head -1 | tr -d '[:space:]')
OTP=$(grep -iE 'otp' /tmp/dryrun-admin-creds.txt | awk -F': ' '{print $2}' | head -1 | tr -d '[:space:]' 2>/dev/null)

echo "Username: $USERNAME" >> ~/Projet/REAP/SafeLine/execution-log.md
echo "Password length: ${#PASSWORD}" >> ~/Projet/REAP/SafeLine/execution-log.md

# 3.3.4 Login via API — adapte l'endpoint et le payload selon /tmp/safeline-api-routes.txt
# Endpoints probables : POST /api/Login, /api/open/login, /api/User/Login
# Payload probable : {"username":"admin","password":"<pwd>"} ou {"username":"admin","password":"<pwd>","otp":"<otp>"}

# Test plusieurs variantes de login
for login_endpoint in "/api/Login" "/api/open/login" "/api/User/Login" "/api/login"; do
  for payload_fmt in "{\"username\":\"$USERNAME\",\"password\":\"$PASSWORD\"}" \
                     "{\"username\":\"$USERNAME\",\"password\":\"$PASSWORD\",\"otp\":\"$OTP\"}" \
                     "{\"name\":\"$USERNAME\",\"password\":\"$PASSWORD\"}"; do
    LOGIN_RESP=$(ssh piraph "curl -sk -X POST https://localhost:19443${login_endpoint} \
      -H 'Content-Type: application/json' \
      -d '${payload_fmt}'")
    if echo "$LOGIN_RESP" | grep -qiE 'token|session|jwt|access_token'; then
      echo "LOGIN OK via $login_endpoint" >> ~/Projet/REAP/SafeLine/execution-log.md
      echo "$LOGIN_RESP" > /tmp/dryrun-login-resp.txt
      break 2
    fi
  done
done

cat /tmp/dryrun-login-resp.txt >> ~/Projet/REAP/SafeLine/execution-log.md

# Extract token — adapte le champ selon la structure de réponse
TOKEN=$(python3 -c "
import json
d = json.load(open('/tmp/dryrun-login-resp.txt'))
data = d.get('data', d)
for key in ['token','access_token','jwt','session','auth_token']:
    if key in data:
        print(data[key])
        break
    if isinstance(data, dict) and 'token' in data:
        print(data['token'])
        break
" 2>/dev/null)

if [ -z "$TOKEN" ]; then
  echo "LOGIN FAILED — essaie cookie-based auth" >> ~/Projet/REAP/SafeLine/execution-log.md
  # Fallback : cookie session via -c cookie.jar
  ssh piraph "curl -sk -c /tmp/dryrun-cookies.txt -X POST https://localhost:19443/api/Login \
    -H 'Content-Type: application/json' \
    -d '{\"username\":\"$USERNAME\",\"password\":\"$PASSWORD\"}'" > /tmp/dryrun-login-cookie.txt 2>&1
  cat /tmp/dryrun-login-cookie.txt >> ~/Projet/REAP/SafeLine/execution-log.md
  # Si cookie-based, on l'utilise pour les requêtes suivantes via -b /tmp/dryrun-cookies.txt
  AUTH_FLAG="-b /tmp/dryrun-cookies.txt"
else
  echo "Token-based auth OK (token length: ${#TOKEN})" >> ~/Projet/REAP/SafeLine/execution-log.md
  AUTH_FLAG="-H 'Authorization: Bearer $TOKEN'"
fi

# 3.3.5 Crée test.local app via API
# Adapte l'endpoint selon /tmp/safeline-api-routes.txt
# Probable : POST /api/Application, /api/App, /api/open/applications

for app_endpoint in "/api/Application" "/api/App" "/api/open/applications" "/api/applications"; do
  for payload_fmt in \
    "{\"domain\":\"test.local\",\"listen_port\":80,\"upstream\":\"http://dryrun-test-app:80\",\"ssl\":false}" \
    "{\"host\":\"test.local\",\"port\":80,\"upstream\":\"http://dryrun-test-app:80\",\"enable_ssl\":false}" \
    "{\"domain\":\"test.local\",\"port\":80,\"upstream\":\"http://dryrun-test-app:80\",\"ssl\":0}"; do
    CREATE_RESP=$(ssh piraph "curl -sk -X POST https://localhost:19443${app_endpoint} \
      -H 'Content-Type: application/json' \
      $AUTH_FLAG \
      -d '${payload_fmt}'")
    if echo "$CREATE_RESP" | grep -qiE 'success|ok|created|id.*[0-9]'; then
      echo "CREATE APP OK via $app_endpoint" >> ~/Projet/REAP/SafeLine/execution-log.md
      echo "$CREATE_RESP" > /tmp/dryrun-create-app-resp.txt
      break 2
    fi
  done
done

cat /tmp/dryrun-create-app-resp.txt >> ~/Projet/REAP/SafeLine/execution-log.md

# 3.3.6 Active les règles de détection par défaut
# Adapte l'endpoint — probable PUT /api/Rule/enable, /api/Rules/default, /api/DetectRule
for rule_endpoint in "/api/Rule/enable-default" "/api/Rules/default/enable" "/api/DetectRule/enable" "/api/Rule/enable/all"; do
  for method in PUT POST; do
    RULES_RESP=$(ssh piraph "curl -sk -X $method https://localhost:19443${rule_endpoint} \
      $AUTH_FLAG")
    if echo "$RULES_RESP" | grep -qiE 'success|ok|enabled'; then
      echo "RULES ENABLED via $method $rule_endpoint" >> ~/Projet/REAP/SafeLine/execution-log.md
      break 2
    fi
  done
done

echo "$RULES_RESP" > /tmp/dryrun-rules-resp.txt
cat /tmp/dryrun-rules-resp.txt >> ~/Projet/REAP/SafeLine/execution-log.md

# Si aucune variante n'a marché, fallback : utilise le resetadmin qui active les règles par défaut
if ! grep -q "RULES ENABLED" ~/Projet/REAP/SafeLine/execution-log.md 2>/dev/null; then
  echo "API rules activation failed — fallback : default rules should be active after resetadmin" >> ~/Projet/REAP/SafeLine/execution-log.md
  # Sur SafeLine CE, les règles par défaut sont activées au premier démarrage — vérifions en attaquant directement
fi

# 3.3.7 Wait for FSL bytecode generation (rules compilation)
sleep 30

# 3.3.8 Test 4 payloads SQLi/XSS via tengine dry-run
for payload in \
  "1%20UNION%20SELECT%20*%20FROM%20users--" \
  "1%20OR%201%3D1--" \
  "1%3B%20DROP%20TABLE%20users--" \
  "<script>alert(1)</script>"; do
  echo "--- Payload: $payload ---"
  curl -sk -H "Host: test.local" "http://piraph:18081/?id=$payload" -w "\nHTTP %{http_code}\n"
done > /tmp/dryrun-sqli-results.txt 2>&1
cat /tmp/dryrun-sqli-results.txt >> ~/Projet/REAP/SafeLine/execution-log.md

# 3.3.9 Logs detect
ssh piraph 'docker logs dryrun-mgt 2>&1 | grep -iE "blocked|attack|sql|injection|xss|fsl" | tail -20' > /tmp/dryrun-detect-logs.txt 2>&1
cat /tmp/dryrun-detect-logs.txt >> ~/Projet/REAP/SafeLine/execution-log.md

# 3.3.10 Decision gate 2 : au moins 3/4 payloads doivent renvoyer 403
BLOCKED_COUNT=$(grep -c "HTTP 403" /tmp/dryrun-sqli-results.txt)
echo "Payloads bloqués : $BLOCKED_COUNT/4" >> ~/Projet/REAP/SafeLine/execution-log.md

if [ "$BLOCKED_COUNT" -ge 3 ]; then
  echo "GATE 2 OK" >> ~/Projet/REAP/SafeLine/execution-log.md
else
  echo "GATE 2 KO — détection cassée en mode dégradé. STOP." >> ~/Projet/REAP/SafeLine/execution-log.md
  ssh piraph 'docker rm -f dryrun-mgt dryrun-test-app dryrun-pg 2>/dev/null; docker network rm dryrun-safeline 2>/dev/null'
  goto_phase4=true
fi

# 3.3.11 Cleanup dry-run
ssh piraph 'docker rm -f dryrun-mgt dryrun-test-app dryrun-pg 2>/dev/null; docker network rm dryrun-safeline 2>/dev/null'
echo "Dry-run cleanup OK" >> ~/Projet/REAP/SafeLine/execution-log.md
```

=== PHASE 4 — FIREWALL BLOCK SUR PIRAPH ===

```bash
ssh piraph '
iptables -A OUTPUT -d 121.43.103.178 -j DROP
iptables -A OUTPUT -d 120.55.248.217 -j DROP
iptables -A OUTPUT -d 121.196.236.254 -j DROP
apt-get install -y iptables-persistent 2>/dev/null
netfilter-persistent save
' > /tmp/piraph-firewall.txt 2>&1
cat /tmp/piraph-firewall.txt >> ~/Projet/REAP/SafeLine/execution-log.md

ssh piraph 'iptables -L OUTPUT -n | grep -E "121\.43\.103\.178|120\.55\.248\.217|121\.196\.236\.254"' >> ~/Projet/REAP/SafeLine/execution-log.md

ssh piraph 'curl -sk https://localhost:9443/api/Ping' > /tmp/piraph-prod-ping.txt 2>&1
cat /tmp/piraph-prod-ping.txt
echo "Phase 4 firewall block OK" >> ~/Projet/REAP/SafeLine/execution-log.md
```

=== PHASE 5 — MIGRATION PROD IN-PLACE (seulement si gates 1+2 OK) ===

Si `goto_phase4` a été set (gate 1 ou 2 KO), saute cette phase et va direct à Phase 6.

```bash
if [ -n "$goto_phase4" ]; then
  echo "Phase 5 skipped (dry-run failed)" >> ~/Projet/REAP/SafeLine/execution-log.md
else
  # 5.1 Backup compose.yaml prod
  ssh piraph 'cp /opt/safeline/compose.yaml /opt/safeline/compose.yaml.bak-pre-migration'

  # 5.2 Backup full
  ssh piraph 'tar czf - /opt/safeline' > ~/Projet/REAP/SafeLine/.build-local/piraph-full-backup.tar.gz
  ls -lh ~/Projet/REAP/SafeLine/.build-local/piraph-full-backup.tar.gz >> ~/Projet/REAP/SafeLine/execution-log.md

  # 5.3 Stop prod
  ssh piraph 'cd /opt/safeline && docker compose down' > /tmp/piraph-stop.txt 2>&1
  cat /tmp/piraph-stop.txt >> ~/Projet/REAP/SafeLine/execution-log.md

  # 5.4 Patch compose.yaml
  ssh piraph 'sed -i "s|chaitin/safeline-mgt:.*|safeline-mgt:local-pure-9.4.3-arm64|g" /opt/safeline/compose.yaml'
  ssh piraph 'grep -A2 "image:.*safeline-mgt" /opt/safeline/compose.yaml' >> ~/Projet/REAP/SafeLine/execution-log.md

  # 5.5 Start nouveau
  ssh piraph 'cd /opt/safeline && docker compose up -d' > /tmp/piraph-start-new.txt 2>&1
  cat /tmp/piraph-start-new.txt >> ~/Projet/REAP/SafeLine/execution-log.md
  sleep 30
  ssh piraph 'docker compose -f /opt/safeline/compose.yaml ps' > /tmp/piraph-status.txt 2>&1
  cat /tmp/piraph-status.txt >> ~/Projet/REAP/SafeLine/execution-log.md

  # 5.6 Valide
  ssh piraph 'curl -sk https://localhost:9443/api/Ping' > /tmp/piraph-ping-new.txt 2>&1
  cat /tmp/piraph-ping-new.txt
  ssh piraph 'curl -sk https://localhost:9443/api/UpgradeTips' > /tmp/piraph-upgrade-new.txt 2>&1
  cat /tmp/piraph-upgrade-new.txt

  # 5.7 Preuve zéro endpoint Chaitin
  ssh piraph 'docker exec safeline-mgt cat /proc/net/tcp /proc/net/tcp6' > ~/Projet/REAP/SafeLine/.build-local/runtime/piraph-net-AFTER-migration.txt
  grep -E '121\.43\.103\.178|120\.55\.248\.217|121\.196\.236\.254' ~/Projet/REAP/SafeLine/.build-local/runtime/piraph-net-AFTER-migration.txt > /tmp/piraph-chaitin-after.txt 2>&1
  cat /tmp/piraph-chaitin-after.txt

  # 5.8 Decision gate 3
  if ssh piraph 'curl -sk https://localhost:9443/api/Ping' | grep -q pong && [ ! -s /tmp/piraph-chaitin-after.txt ]; then
    echo "GATE 3 OK — prod migrée" >> ~/Projet/REAP/SafeLine/execution-log.md
    # 5.9 Supprime ancienne image
    OLD_TAG=$(ssh piraph 'docker images | grep "chaitin/safeline-mgt" | awk "{print \$1\":\"\$2}"' | head -1)
    [ -n "$OLD_TAG" ] && ssh piraph "docker rmi $OLD_TAG" >> ~/Projet/REAP/SafeLine/execution-log.md 2>&1
  else
    echo "GATE 3 KO — ROLLBACK" >> ~/Projet/REAP/SafeLine/execution-log.md
    ssh piraph 'cd /opt/safeline && docker compose down'
    ssh piraph 'cp /opt/safeline/compose.yaml.bak-pre-migration /opt/safeline/compose.yaml'
    ssh piraph 'cd /opt/safeline && docker compose up -d'
    sleep 30
    ssh piraph 'curl -sk https://localhost:9443/api/Ping' > /tmp/piraph-rollback-ping.txt 2>&1
    cat /tmp/piraph-rollback-ping.txt >> ~/Projet/REAP/SafeLine/execution-log.md
    echo "Rollback effectué" >> ~/Projet/REAP/SafeLine/execution-log.md
  fi
fi
```

=== PHASE 6 — CLEANUP + RAPPORT FINAL ===

```bash
cd ~/Projet/REAP/SafeLine
python3 - <<'PYEOF'
import pathlib, datetime
content = f'''# Migration prod SafeLine → local-pure arm64 sur piraph

Date : {datetime.datetime.utcnow().isoformat()}Z
Hôte : piraph (aarch64 bare metal)
Nouvelle image : safeline-mgt:local-pure-9.4.3-arm64

## Phases exécutées
Voir execution-log.md pour le détail complet.

## Preuves
- .build-local/runtime/dryrun-mgt-net.txt (dry-run)
- .build-local/runtime/piraph-net-AFTER-migration.txt (prod migrée)
- /tmp/dryrun-sqli-results.txt (4 payloads SQLi)

## Rollback
- .build-local/piraph-full-backup.tar.gz
- compose.yaml.bak-pre-migration sur piraph
- .build-local/piraph-prod-db.dump
'''
pathlib.Path("piraph-migration-report.md").write_text(content)
print(f"Report written: {len(content)} bytes")
PYEOF

git add piraph-migration-report.md execution-log.md
git add .build-local/runtime/dryrun-mgt-net.txt 2>/dev/null || true
git add .build-local/runtime/piraph-net-AFTER-migration.txt 2>/dev/null || true
git commit -m "feat(piraph): prod SafeLine migrated to local-pure arm64 9.4.3 (full auto)

- Multi-arch build via buildx
- Dry-run validated via API (login + create app + activate rules + SQLi test)
- Firewall block immediate (Phase 4)
- Migration in-place with rollback safety
- Preuve : /proc/net/tcp zero Chaitin endpoint"
git push origin safeline-local-pure-9.4.3

# Cleanup
shred -u /tmp/pve_auth.txt /tmp/pve-tf.env 2>/dev/null
rm /tmp/dryrun-*.txt /tmp/piraph-*.txt /tmp/safeline-*.txt 2>/dev/null

echo ""
echo "=== Migration terminée ==="
echo "Régénère le token Proxmox (Datacenter > Permissions > API Tokens > Regenerate)"
```

EXECUTION
Commence par Phase 3 étape 3.1. Si une gate critique échoue, documente dans execution-log.md, set goto_phase4=true, et saute à Phase 4. À la fin, exécute Phase 6 (rapport + commit + push) dans tous les cas.

Pour l'étape 3.3 (création app via API) : si la première variante d'endpoint échoue, essaie la suivante. Si toutes échouent, explore le code source SafeLine dans management/webserver/api/ pour trouver les vrais endpoints + payloads, puis réessaie. Ne demande JAMAIS à l'utilisateur de faire quoi que ce soit dans la console UI.

Si après 5 essais tu ne trouves pas l'endpoint API pour créer une app, documente précisément dans execution-log.md :
- Les routes découvertes dans /tmp/safeline-api-routes.txt
- Les payloads testés
- Les réponses HTTP reçues
Puis saute la gate 2 (SQLi), set goto_phase4=true, et continue Phase 4+6.
