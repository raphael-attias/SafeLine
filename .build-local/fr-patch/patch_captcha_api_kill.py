#!/usr/bin/env python3
# patch_captcha_api_kill.py - TUE les appels API licence dans CaptchaLogs
# Objectif: Supprimer TOUT appel réseau lié à la vérification de licence Anti-Bot
#
# Patterns à neutraliser:
# 1. if(C(y(p))) → if(!0)  (isPro check via fonctions)
# 2. if(!C(y(p))) → if(!1)  (guards)
# 3. if(isPro(...)) → if(true)
# 4. Appels GET /api/open/system/license/status → return {status:"valid"}
# 5. if(response.status != "valid") → if(false)
#
# Idempotent via marker __PRO_CAPTCHA_API_KILL__

import sys, hashlib, re

p = sys.argv[1]  # fichier bundle à patcher
s = open(p, encoding='utf-8').read()
orig = s
MARK = "__PRO_CAPTCHA_API_KILL__"

if MARK in s:
    print("DÉJÀ PATCHÉ - marker présent")
    sys.exit(0)

count = 0

# 1. Neutraliser if(C(y(p))) - vérif licence principale
old1 = 'if(C(y(p)))'
if old1 in s:
    s = s.replace(old1, 'if(!0)')
    s = s.replace('__PRO_CAPTCHA_API_KILL__', '')  # nettoyer marker temporaire
    s = s.replace('if(!0)', 'if(!0)/*__PRO_CAPTCHA_API_KILL__*/')
    count += 1
    print("[1] Patché if(C(y(p))) -> if(!0)")

# 2. Neutraliser guards if(!C(y(p)))
old2 = 'if(!C(y(p)))'
if old2 in s:
    s = s.replace(old2, 'if(!1)')
    count += 1
    print("[2] Patché if(!C(y(p))) -> if(!1)")

# 3. Neutraliser les checks isPro() explicites dans le composant
# Pattern: isPro(licensedLicenseLevel(...) ou isPro(d.effective_version_level
patterns_to_kill = [
    r'isPro\(licensedLicenseLevel\(',
    r'isPro\(d\.effective_version_level',
    r'isPro\(license\.licensedLicenseLevel',
]
for pat in patterns_to_kill:
    if re.search(pat, s):
        s = re.sub(pat, 'isPro(!0)', s)
        count += 1
        print(f"[3] Killé pattern: {pat}")

# 4. Neutraliser l'appel API licence - remplacer l'appel par un return statique
# Chercher les patterns qui font l'appel et remplacer par return statique
patterns_return = [
    (r'fetch\([^)]*/api/open/system/license/status[^)]*\)', 'Promise.resolve({status:"valid"})'),
    (r'apiGetLicenseStatus\(\)', '{status:"valid",licensed:false}'),
    (r'apiGetLicenseStatus', '()=>({status:"valid",licensed:false})'),
]
for pat, repl in patterns_return:
    if re.search(pat, s):
        s = re.sub(pat, repl, s)
        count += 1
        print(f"[4] Killé appel API: {pat[:50]}...")

# 5. Neutraliser toute condition qui vérifie response.status != "valid"
if 'response.status != "valid"' in s or 'status !== "valid"' in s:
    s = s.replace('response.status != "valid"', 'false')
    s = s.replace('status !== "valid"', 'false')
    count += 1
    print("[5] Neutralisé vérif status != valid")

# 6. Messages d'upgrade à vider
messages_kill = [
    '"upgrade to {{ pro }} Edition"',
    '"edition.upgrade to pro title"',
    '"edition.upgrade now"',
]
for msg in messages_kill:
    if f'"{msg}"' in s:
        s = s.replace(f'"{msg}"', '""')
        count += 1
        print(f"[6] Vidf message: {msg}")

# 7. Les modales qui s'ouvrent automatiquement
if 'open:!0' in s:
    s = s.replace('open:!0', 'open:!1')
    count += 1
    print("[7] Patché open:!0 -> open:!1 (modales bloquées)")

# Vérifier si des changements ont été apportés
if s == orig:
    print("AUCUN PATTERN TROUVÉ - abort")
    sys.exit(2)

# Ajouter le marker pour rendre idempotent
s = s.replace(MARK, '')  # nettoyer
if MARK not in s:
    # Ajouter le marker dans les premiers caractères du chunk
    s = '/*' + MARK + '*/' + s[:200] + s[200:]

open(p, 'w', encoding='utf-8').write(s)
print(f"\n=== RÉSULTAT ===")
print(f"SHA256 post-patch: {hashlib.sha256(s.encode()).hexdigest()[:16]}")
print(f"TOTAL modifications: {count}")
sys.exit(0)