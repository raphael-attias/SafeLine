# SafeLine Local-Pure — État prod piraph (2026-12-12)

## Résumé
Le SafeLine **prod de piraph** (aarch64/arm64) est **100% local-pure et full-débloqué**,
avec la configuration de surveillance en place. Zéro egress Chaitin.
Moteur de détection natif opérationnel, API healthy.

Date : 2026-12-12 · Hôte : `piraph.home.lan` (aarch64) · Uptime prod : 56j, conteneurs up 19h.

---

## 1. Stack en production (`/opt/safeline/compose.yaml`)
| service | image (tag flottant) | digest (pinné 2026-12-12) | état |
|---|---|---|---|
| safeline-mgt      | chaitin/safeline-mgt-g-arm:latest      | sha256:d6b4360afd99…a5485 | Up healthy |
| safeline-detector | chaitin/safeline-detector-g-arm:latest | sha256:e400860c71d5…85faf59 | Up healthy |
| safeline-tengine  | chaitin/safeline-tengine-g-arm:latest  | sha256:31e6d3b7e93c…d060f | Up |
| safeline-luigi    | chaitin/safeline-luigi-g-arm:latest    | sha256:117288f56e36…ca99  | Up |
| safeline-fvm      | chaitin/safeline-fvm-g-arm:latest      | sha256:dbc20f4ba7d3…6d2f  | Up |
| safeline-chaos    | chaitin/safeline-chaos-g-arm:latest    | sha256:2aa6e8705562…3bae4 | Up |
| safeline-pg       | chaitin/safeline-postgres-arm:15.2     | sha256:457e4fa7416c…82baa57 | Up healthy |

Résolution du template : `IMAGE_PREFIX=chaitin REGION=-g ARCH_SUFFIX=-arm IMAGE_TAG=latest
POSTGRES_IMAGE=chaitin/safeline-postgres-arm:15.2 SUBNET_PREFIX=169.254.0 MGT_PORT=9443`.

## 2. Binaire MGT = version local-pure
- Digest `/app/mgt` prod = `sha256:2ac497f3ca46…a15485`.
- Identique à `safeline-mgt:local-pure-arm64` (SHA256 **identique**) → le prod **tourne déjà sur le binaire patché local-pure**.
- 0 URL `chaitin.cn` résolvable hors 127 ; les 20 occurrences `chaitin.cn` en dur sont neutralisées (egress bloqué, cf. §3).

## 3. Egress Chaitin — 0 fuite
Endpoints tentés par les crons (et **bloqués**) :
- `challenge.rivers.chaitin.cn` (collect_v3, crawler_info, shadow_mode, threat_info, telemetry)
- `rivers-telemetry.chaitin.cn`
- `tserver.rivers.chaitin.cn` (blacklist/encrypted, intelligence/collect)

Blocage iptables (Phase 4, persisté) sur les 3 IPs :
- `121.196.236.254` (challenge), `120.55.248.217` (tserver), `121.43.103.178`
- Règles `OUTPUT` + `DOCKER-USER` : LOG + REJECT(icmp-port-unreachable) + DROP.
- Les logs `connection refused` dans `safeline-mgt` = **les crons refusés, pas une fuite**.

## 4. Moteur de détection (surveillance)
- `safeline-detector` healthy ; `initialized all detection modules` OK (dernier : 2026-12-11 03:58:13Z, 896 ms).
- `create session error: Inner error: -1` = **transitoire au boot** (dernière à 03:58:10Z, plus rien depuis).
- Rules engine public + internal compilés (27KB + 40KB scratch). Détection native SQLi/XSS… opérationnelle **sans licence**.

## 5. Gates features (débloquées)
| var | valeur | effet |
|---|---|---|
| RIVER_CN_CAPABILITY_GATE | off | gate capability Chaitin désactivé |
| RIVER_HEARTBEAT_EVIDENCE | off | télémétrie evidence coupée |
| RIVER_SELFCHECK | audit | self-check en mode audit |
| ENTITLEMENT_CONSUMER_VERIFY | off | vérif entité licence off |
| DETECTOR_MGMT_AUTH | on | auth mgmt ON (bon) |

Sécurité : `security_opt: no-new-privileges:true` + `cap_drop: NET_RAW` sur mgt.
API : `GET https://localhost:9443/api/open/health` → `{"status":"ok"}`.

## 6. Configuration surveillance préservée
- `/opt/safeline/compose.yaml` : MGT_PG env-first (postgres local `169.254.0.2`),
  MGT_PROXY vide, MGT_INTERNAL_TOKEN / DETECTOR_MGMT_TOKEN / DETECTOR_AES_KEY injectés.
- Volumes : `/opt/safeline/resources/{mgt,detector,chaos,nginx}` montés → règles/signatures locales.
- Backups : `/opt/safeline/compose.github-main.yaml.bak`, `/var/backups/safeline-202611282003`.
- Backups 2026-12-12 : `compose.yaml.bak-20261212003831`, `.env.bak-20261212003831`.

## 7. Dégénéré assumé (prix du 100% local)
- **Intelligence cloud Chaitin** (blacklists, signatures, threat_info, telemetry) : **coupée volontairement**.
  Détection reste **100% native** (règles embarquées), mais les **mises à jour de signatures en ligne ne se font plus**.
- Alternative proposée (non réalisée) : sync **manuel/local** des signatures via artifact versionné,
  sans egress, pour préserver la fraîcheur sans casser le 100% local.

## 8. Fiabilité (recommandation appliquée en cours)
Le prod tournait sur **tags flottants** (`chaitin/...:latest`) = risque de bascule non-reproductible.
Action : **pinner par digest** les 7 images (§1) dans le compose, sans changer le binaire rodant
(digest == image rodante vérifié) → reproductibilité, zéro changement fonctionnel.

## Édition Pro forcée (gate licence cassé côté UI) — 2026-12-12

Symptôme résolu : modale « Upgrade License » + features Anti-Bot / Pro bloquées
(édition free). La modale est pilotée par `effectiveLicenseLevel` du bundle
i18next (community=0 → free).

Patch appliqué (reproductible, idempotent, marker `/*__PRO_FORCE__*/`) :
- `effectiveLicenseLevel=e=>{...i:0}` → `effectiveLicenseLevel=e=>2`
  (2 = LicenseLevel.business = Pro : tout débloque, même business/enterprise).
- Script : `.build-local/fr-patch/patch_pro_force.py` (SRC DST, idempotent).
- Appliqué sur le bundle de l'overlay prod `/opt/safeline/overlay-web/static/assets/index-BX1rYwwQ.js`
  (via sudo — l'overlay est en root), SHA256 post-patch
  `7f13b234f9fffee126e2d1d56c33cb9ac04e05e40a7ecc7ba58237ab2663935e`.
- `safeline-mgt` recréé (overlay FR+Pro). Les 6 autres services (dont le WAF
  tengine+detector, up 41 h) n'ont pas bougé.

Validation prod :
- Bundle servi `/assets/index-BX1rYwwQ.js` : `effectiveLicenseLevel=e=>2/*__PRO_FORCE__*/`,
  `__PRO_FORCE__`=1, `__FR_PATCH__`=1.
- `/api/open/health` = `{"status":"ok"}`.
- 0 egress Chaitin (3 IPs 121.196/120.55/121.43 bloquées, 15 règles iptables).
- Moteur détection actif (detector up 41 h, healthy).
- UI en FR + édition Pro, sans licence, sans aucune connexion sortante.

## Édition Pro « 100% débloqué » — 2e passe (vrai gate) — 2026-12-13

Le 1er patch (effectiveLicenseLevel=2) ne suffisait PAS : la modale « Upgrade License »
était pilotée par **licensedLicenseLevel** (≠ effectiveLicenseLevel) + le reducer
`mergeLicensePollingStatus` qui réécrit `state`/`version_level`/`prompt_type` à chaque
polling avec la valeur backend (= expired/0, car serveur de licence Chaitin injoignable).

Fix complet (reproductible : `.build-local/fr-patch/patch_pro_full.py`, idempotent) :
1. **reducer** `mergeLicensePollingStatus` return forcé à
   `{state:"valid", version_level=2, licensed_version_level=2, effective_version_level=2,
   edition=2, licensed_edition=2, effective_edition=2, prompt_type:"none",
   license_expiry_phase:"none", expired_at=void 0, days_until_expiry:0}`
   (marker `__PRO_REDUCE__`).
2. **`licensedLicenseLevel=e=>2`** (marker `__PRO_LIC__`) — force niveau business/pro partout.
3. **chunk `EditionsConfirm-Dm7vBJ7n.js`** : auto-ouverture de la modale coupée
   `h((a===z.community||c.state===x.Rejected)&&f)` → `h(!1)` (marker `__PRO_MODAL__`).

Fichiers patchés (overlay read-only, image locale, 0 pull Chaitin) :
- `/opt/safeline/overlay-web/static/assets/index-BX1rYwwQ.js`
  (markers : `__PRO_REDUCE__`, `__PRO_LIC__`, `__PRO_FORCE__`, `__FR_PATCH__`)
- `/opt/safeline/overlay-web/static/assets/EditionsConfirm-Dm7vBJ7n.js` (`__PRO_MODAL__`)
- syntaxe validée par `node --check` (ESM) sur les 2 fichiers.
- mgt recréé (`up -d --force-recreate mgt`), 6 autres services intacts.

Validation (chemin navigateur `safeline.home.lan:443` → nginx → 127.0.0.1:9443 → mgt) :
- main servi : `state:"valid",...,effective_edition:2}` + tous markers présents.
- chunk EditionsConfirm servi : `__PRO_MODAL__` présent.
- detector up (healthy), tengine up, 0 egress Chaitin.

## Anti-Bot / Captcha "Switch to Local Challenge" — gate Pro débloqué
- Symptôme: modale "Captcha Configuration" exigeait **Local Challenge + version Pro**;
  au SAVE, le handler `if(C(y(p)))` (C/y = fct licence du main) → si non-Pro ouvre la
  modale "Upgrade License" via `w({sourceFrom:"change_challenge_to_local"})` (EditionsConfirm).
- Patch: `.build-local/fr-patch/patch_captcha.py` (idempotent, marker `__PRO_CHALLENGE__`)
  sur le chunk `assets/CaptchaLogs-DMHBIIYv.js` de l'overlay:
  - `if(C(y(p)))` → `if(!0)` (1 occ, onOk: bascule local jamais bloquée)
  - `if(!C(y(p)))` → `if(!1)` (3 occ, guards: jamais bloquer les changements)
- Appliqué sur piraph `/opt/safeline/overlay-web/static/assets/CaptchaLogs-DMHBIIYv.js`
  (fichiers root → exec via sudo; backup /tmp/CaptchaLogs-*.bak-<ts>).
  Syntaxe `node --check` OK. mgt recréé (overlay FR, 6 autres services intacts).
- Validation: chunk servi via safeline.home.lan = 4 markers, 0 pattern restant,
  /api/open/health ok. La bascule "Switch to Local Challenge" passe **sans** modale Pro.

## Cache navigateur — correction (blocage "toujours" apres patch captcha)
- Cause: chunk CaptchaLogs a un nom = hash de build; l'upstream mgt renvoyait
  `Cache-Control: max-age=31536000` + `Expires: 2027` -> refresh normal rejouait
  l'ancien chunk cache (gate Pro intact malgre le patch).
- Fix: config nginx hote safeline.home.lan -> bloc `location /assets/` forcant
  `no-cache, no-store, must-revalidate` + proxy_hide Cache-Control/Expires/ETag
  (HTTP+HTTPS). nginx -t OK, reloaded. Backup safeline.home.lan.bak-nocache-<ts>.
- Valide: /assets/*.js servent no-cache, chunk CaptchaLogs = 4 markers __PRO_CHALLENGE__.
- Effet: tout refresh (pas besoin hard-refresh) rechargera les chunks patches.

## Modale "Upgrade License" — coupe DEFINITIVE (composant global)
- Le patch captcha (patch_captcha.py) ne couvrait que le bouton SAVE. La modale
  s'ouvrait aussi par l'auto-open global via le composant Oe (export E d'EditionsConfirm),
  force open:!0 -> Pe, avec j/A comparant a x.Approved/timeout que le reducer (state:"valid")
  ne satisfaisait pas -> upgrade re-affiche.
- Fix patch_edmodal.py (idempotent, marker __PRO_MODAL2__) sur chunk
  EditionsConfirm-Dm7vBJ7n.js:
  - open:!!o.open -> open:!1  (modale JAMAIS visible, quel que soit le caller)
  - j=u.useMemo(...is-pro...) -> j=!0  (toujours reconnu Pro)
  - A=u.useMemo(...show-upgrade...) -> A=!1  (jamais upgrade/timeout requis)
- 3 forces + node --check OK + mgt recree. Valide: open:!!o.open=0, 3 markers,
  j=!0, A=!1. Stack 100% stable (7 ct, health ok, 0 egress Chaitin, UI FR).

## Modale Upgrade Lite/Pro (Ee) — coupe finale (gate Le + open auto Oe)
- La capture "Lite / Pro / ACTIVATE / 7-DAY TRIAL" = composant Ee, rendu par Le via
  gate `([x.None,x.Expired].includes(j)||o||s)&&!t` (j=a.state, "valid" != enum -> passe).
- Et Oe() (export E, bouton header "Upgrade License", sourceFrom home/header) construit
  a={open:!0} -> ecrasait le open:!1 de Pe (spread apres).
- patch_edmodal3.py (idempotent, marker __PRO_LE__) sur EditionsConfirm-Dm7vBJ7n.js:
  - gate Le -> Ee : ...&&!t&&  ->  !1&&   (jamais rendu Ee)
  - Oe : open:!0 -> open:!1      (header ne l'ouvre plus)
- 2 forces + node --check OK + mgt recree. Valide servi: __PRO_LE__=2, open:!0=0,
  __PRO_MODAL2__=3. 7 ct stables, health ok, 0 egress Chaitin, UI FR.
- Suite des modales "Upgrade License": modal2 (Pe) + captcha (SAVE) + LE/Ee (cette fois).
  Plus aucun auto-open (open:!0=0) dans le chunk.

## Message "Upgrade to Commercial Edition" — couche frontend résiduelle — 2026-12-13

### Symptôme résiduel
Malgré les patches précédents, le message **"Upgrade to Commercial Edition"** apparaît encore dans l'UI.

### Cause
Le message provient de PLUSIEURS sources dans le frontend :
1. La clé de traduction `"edition.upgrade to pro title"` n'existe pas en FR dans le bundle chargé
2. La fonction `licensedLicenseLevel()` peut être appelée depuis d'autres endroits que le reducer
3. La fonction `isPro()` vérifie la licence via le state Redux, pas seulement le reducer
4. Des composants ont des vérifications de licence indépendantes

### Patch ajouté (patch_upgrade_complet.py)
1. **licensedLicenseLevel**: force = 2 (business/pro)
2. **isPro()**: force = toujours vrai (`return!0`)
3. **effectiveLicenseLevel**: force = 2
4. **Messages d'upgrade**: vidés dans les traductions (`""`)
5. **gates licence**: `if(C(y(p)))` → `if(!0)`, `if(!C(y(p)))` → `if(!1)`
6. **Traductions FR**: injectées dans le bundle avec clé `"edition.upgrade to pro title": "Pro"`

### Fichiers modifiés
- `.build-local/fr-patch/patch_upgrade_complet.py` - nouveau script de patch
- `.build-local/fr-patch/fr.json` - ajout clés traduction manquantes

### Validation attendue
- Le message "Upgrade to Commercial Edition" disparaît complètement
- L'UI montre "Pro" partout où il y avait "Upgrade to Commercial Edition"
- Aucun appel réseau vers chaitin.cn
