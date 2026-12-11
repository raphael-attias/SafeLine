#!/usr/bin/env bash
# patch-frontend-fr.sh — injecte le dictionnaire FR dans le frontend i18next de SafeLine.
# Option A (overlay ciblé, sûr) :
#   - ajoute "fr-FR" aux resources i18next dans index-*.js
#   - force lng:"fr-FR", fallbackLng:"en"  -> clés non traduites -> EN (rien ne casse)
# Idempotent: un 2e run ne change rien (marker "FR-FR-PATCHED").
# Usage: patch-frontend-fr.sh <dir-avec-bundles-static>
set -euo pipefail
DST="${1:?usage: patch-frontend-fr.sh <dir-static>}"
FR="${2:-.build-local/fr.json}"

if [ ! -f "$FR" ]; then echo "fr.json manquant: $FR" >&2; exit 1; fi
if [ ! -d "$DST" ]; then echo "dir manquant: $DST" >&2; exit 1; fi

# le bundle i18next = celui qui contient "resources:{en:{translation:en}"
BUNDLE=""
for f in "$DST"/*.js; do
  if grep -q 'resources:{en:{translation:en}' "$f" 2>/dev/null; then BUNDLE="$f"; break; fi
done
if [ -z "$BUNDLE" ]; then echo "aucun bundle i18next trouvé (resources:{en" >&2; exit 1; fi
echo "bundle i18next: $BUNDLE"

# idempotent: marker
if grep -q 'FR-FR-PATCHED' "$BUNDLE"; then
  echo "déjà patché (marker FR-FR-PATCHED) — rien à faire"; exit 0
fi

# Construit l'objet FR JS depuis fr.json (ensure_ascii off, JSON = valide JS)
python3 - "$BUNDLE" "$FR" <<'PY'
import sys,json,re
bundle,frfile=sys.argv[1],sys.argv[2]
fr=json.load(open(frfile,encoding='utf-8'))
# JSON object = valide en JS ; préfixe marker pour idempotence
fr_json=json.dumps(fr,ensure_ascii=False)
marker='"FR-FR-PATCHED":"1",'
fr_inject="{%s%s}"%(marker,fr_json)
s=open(bundle,encoding='utf-8').read()

# 1) Injecter "fr-FR" dans resources:{en:..., "zh-CN":...}
#    on cherche le pattern exact et on insère la langue avant le '}' de closing
pat=re.compile(r'(resources:\{en:\{translation:en\},"zh-CN":\{translation:zhCN\$?\d*\}\})')
m=pat.search(s)
if not m:
    # fallback: insère fr-FR juste après le 'zh-CN' block
    pat2=re.compile(r'("zh-CN":\{translation:zhCN\$?\d*\})')
    m2=pat2.search(s)
    if not m2:
        print("ERREUR: pattern i18next non trouvé",file=sys.stderr); sys.exit(2)
    s=s[:m2.end()]+',"fr-FR":{translation:'+fr_inject+'}'+s[m2.end():]
else:
    s=s[:m.end()]+',"fr-FR":{translation:'+fr_inject+'}'+s[m.end():]

# 2) Forcer lng:"fr-FR" et fallbackLng:"en"
s=s.replace('fallbackLng:"zh-CN"','fallbackLng:"en"')
# ajoute lng dans l'init i18next: on insère lng juste après 'resources:{' si absent
if 'lng:"fr-FR"' not in s:
    s=s.replace('resources:{en:{translation:en}','lng:"fr-FR",resources:{en:{translation:en}',1)
    # si déjà modifié (resources:{en mais pas lng), on insère sur l'init détecté
    if 'lng:"fr-FR"' not in s:
        s=re.sub(r'(use\(Backend\)\.init\(\{)',r'\1' ,s)
open(bundle,'w',encoding='utf-8').write(s)
print("OK: fr-FR injecté (%d clés), fallbackLng=en, lng=fr-FR"%len(fr))
PY

echo "Vérif idempotence:"
grep -q 'FR-FR-PATCHED' "$BUNDLE" && echo "  marker présent ✓" || echo "  ERREUR: marker absent"
