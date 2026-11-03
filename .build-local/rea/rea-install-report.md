# MISSION 1 — REA installé et validé comme MCP server local

_Généré le 2026-10-29 (Europe/Paris). Machine : macOS arm64, Homebrew._

## État REA après ce run

| Élément | Résultat |
|---|---|
| Repo cloné | `~/rea` (HEAD `21b192706d2d273baa9dd9de29c2afb77bd5955e`, version `rea-agents 6.8.0`) |
| Dépendances | `npm ci` OK — 730 packages, 0 vulnérabilité |
| Build | OK — runtime compilé `dist/mcp/main.js` (22 KB) + `dist/cli-runtime/*` produits via `npm run compile` |
| Entrypoint MCP | `/opt/homebrew/bin/node /Users/rapatt/rea/scripts/rea.mjs mcp` (stdio) |
| Node requis | `^24.22.1 \|\| >=26.12.1` — le `node` système (24.18.0) était trop ancien → on force **node 26.12.1** (chemin absolu dans config) |
| Ghidra | **12.2** (bottled) à `/opt/homebrew/opt/ghidra/libexec`, `analyzeHeadless` à `.../support/analyzeHeadless`, build vérifié 12.1.4 |
| JDK pour Ghidra | **openjdk 25.0.5.0.3** (keg-only `openjdk@25`) → `JAVA_HOME=/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home` |
| Handshake MCP | **OK** — `serverInfo {name:"rea", version:"6.8.0"}`, capabilities tools+prompts |
| Tools exposés | **231 tools** (liste complète sauvegardée `.build-local/rea/tools-list-raw.json`) |
| Test binaire trivial | **OK** — open_binary + binary_overview + list_strings sur /tmp/rea-test/hello (Mach-O arm64), provider **ghidra 12.2** confirmé |
| `rea doctor` | ghidra **healthy** (java 25.0.5.0.3, decompiler mac_arm_64, headless OK) ; seuls hopper/ida « not configured » (optionnels) |
| Config `~/.codex/config.toml` | section `[mcp_servers.rea]` **présente + TOML validé** |

## Bloquant rencontré et corrigé

La première tentative de smoke test échouait en `provider_unavailable` :
REA chargeait `/usr/bin/java` = **Temurin 17**, mais **Ghidra 12.2 exige un JDK 25+**.
Correction : ajout de `JAVA_HOME` pointant vers `openjdk@25` dans l'env de REA
(à la fois dans `config.toml` et dans le client de test). Après cela, Ghidra devient
« healthy » et l'analyse native fonctionne.

## Section [mcp_servers.rea] finale (config.toml)

```toml
[mcp_servers.rea]
enabled = true
required = true
command = "/opt/homebrew/bin/node"
args = ["/Users/rapatt/rea/scripts/rea.mjs", "mcp"]
env = { "GHIDRA_INSTALL_DIR" = "/opt/homebrew/opt/ghidra/libexec", "JAVA_HOME" = "/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home" }
cwd = "/Users/rapatt/rea"
startup_timeout_sec = 30.0
tool_timeout_sec = 300.0
```

_Déviations par rapport au template de la mission (justifiées) :_
- `command` = chemin **absolu** du node 26 (le `node` nu résolvait vers 24.18.0, incompatible).
- `args` = `scripts/rea.mjs mcp` (entrypoint réel de rea 6.8.0 ; il n'existe **pas** de `dist/index.js`).
- `env` ajoute `JAVA_HOME` (obligatoire : Ghidra 12.2 → JDK 25+).
- `startup_timeout_sec` 30 s et `tool_timeout_sec` 300 s (analyses Ghidra lentes).

## Tools REA pertinents pour le reverse de yanshi (binaire C++ Linux ELF)

`open_binary`, `close_binary`, `binary_overview`, `list_strings`, `search_strings`,
`list_procedures`, `search_procedures`, `procedure_info`, `procedure_pseudo_code`
(décompilation), `procedure_assembly`, `procedure_callers`, `procedure_callees`,
`procedure_references`, `xrefs`, `analyze_function`, `batch_decompile`, `decompile_all`,
`get_call_graph`, `inspect_elf_notes`, `inspect_native_exports`, `inspect_native_load_image`,
`address_to_file_offset`, `search_bytes`, `read_bytes`, `execute_rizin_command`,
`inspect_analysis_settings`, `update_analysis_settings`.

_Aucun tool « patch_bytes » dans le catalogue → le patch binaire (Phase B) se fera via
byte-patch Python (équivalent r2pipe) : lecture fichier → offset via `address_to_file_offset`
→ écriture bytes → vérification._

## Prochaine étape

TOUT EST OK. **Relancer Codex** : les tools `mcp__rea__*` (231) seront disponibles,
avec Ghidra 12.2 comme backend d'analyse native. On peut enchaîner la **MISSION 2**
(reverse de `yanshi`, patch ciblé, image patchée, validation réseau, smoke test WAF).

## Contraintes respectées

- Aucune API LLM cloud (REA est 100 % local, Ghidra headless local).
- Uniques touches WAN : clone de `~/rea` + `brew install ghidra openjdk@25 node`
  (setup des outils de RE, une fois). Le runtime SafeLine demeurera 100 % local.
- Backup `~/.codex/config.toml.bak.<ts>` fait avant toute modification ; TOML validé après.
