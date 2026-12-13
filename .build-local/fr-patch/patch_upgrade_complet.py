#!/usr/bin/env python3
# patch_upgrade_complet.py - patch complet pour neutraliser TOUS messages d'upgrade
# 
# Symptôme: "Upgrade to Commercial Edition" apparaît malgré les autres patches
#
# Cause racine: Le frontend fait des vérifications de licence indépendantes:
# - isPro() qui dépend de licensedLicenseLevel()
# - Des conditions dans les composants qui affichent des modales
# - Messages de traduction non traduits
#
# Solution:
# 1. Forcer licensedLicenseLevel = 2 partout
# 2. Neutraliser isPro() → toujours true
# 3. Neutraliser les conditions d'affichage de modale upgrade
# 4. Vider les messages d'upgrade dans les traductions
#
# Idempotent via marker __PRO_UPGRADE_COMPLET__

import sys, hashlib, re

p = sys.argv[1]  # fichier bundle à patcher
s = open(p, encoding='utf-8').read()
orig = s
MARK = "__PRO_UPGRADE_COMPLET__"

if MARK in s:
    print("DÉJÀ PATCHÉ - marker présent")
    sys.exit(0)

count = 0

# 1. Forcer licensedLicenseLevel = 2 (si pas déjà fait)
old1 = 'const licensedLicenseLevel=e=>{var n,i;return(i=(n=e.licensed_version_level)!=null?n:e.version_level)!=null?i:0}'
new1 = 'const licensedLicenseLevel=e=>2/*__PRO_LIC2__*/'
if old1 in s:
    s = s.replace(old1, new1, 1)
    count += 1
    print("[1] Force licensedLicenseLevel=2")

# 2. Forcer isPro = toujours vrai (dans la fonction)
# Chercher la définition de isPro
old2 = 'function isPro(e){return e===LicenseLevel.edition||e===LicenseLevel.business}'
new2 = 'function isPro(e){return!0}'  # !0 = true
if old2 in s:
    s = s.replace(old2, new2, 1)
    count += 1
    print("[2] Force isPro()=true")

# 3. Neutraliser l'appel isPro(store...) qui vérifie le store
# Pattern: isPro(store.getState().auth.license) -> isPro(2) ou isPro(!0)
old3 = 'isPro(store.getState().auth.license.licensedLicenseLevel)'
if old3 in s:
    s = s.replace(old3, 'isPro(2)')
    count += 1
    print("[3] Force isPro(licence) = true")

# 4. Vider les messages d'upgrade dans les traductions
patterns_to_clear = [
    '"upgrade to {{ pro }} Edition"',
    '"upgrade to {{ business }} edition"',  
    '"edition.upgrade to pro title"',
    '"edition.upgrade now"',  # bouton upgrade
]
for pat in patterns_to_clear:
    if f'"{pat}"' in s:
        s = s.replace(f'"{pat}"', '""')
        count += 1
        print(f"[4] Vidf message: {pat}")

# 5. Neutraliser les conditions qui affichent les modales
# Pattern: if(C(y(p))) ou similar qui vérifient la licence
# C(y(p)) = check licence -> si faux, ouvre modale
old5 = 'if(C(y(p)))'
if old5 in s and '__PRO_CHALLENGE__' not in s:
    s = s.replace(old5, 'if(!0)')  # toujours true, jamais ouvre
    count += 1
    print("[5] Force gate licence = true")

old5b = 'if(!C(y(p)))'
if old5b in s:
    s = s.replace(old5b, 'if(!1)')  # toujours false
    count += 1
    print("[5b] Force gate licence = false")

# 6. S'assurer que effectiveLicenseLevel = 2
old6 = 'effectiveLicenseLevel=e=>{var n,i;return(i=(n=e.effective_version_level)!=null?n:e.version_level)!=null?i:0}'
new6 = 'effectiveLicenseLevel=e=>2/*__PRO_EFF__*/'
if old6 in s:
    s = s.replace(old6, new6, 1)
    count += 1
    print("[6] Force effectiveLicenseLevel=2")

# 7. Neutraliser tout else if qui déclenche modale Pro
# Pattern: else if(licence pas Pro) { ouvrir modale }
# Chercher et neutraliser
old7 = 'case LicenseLevel.community'
if old7 in s:
    s = s.replace(old7, 'case 0/*__PRO_CASE__*/')
    count += 1
    print("[7] Neutralise case community")

if s == orig:
    print("AUCUN PATTERN TROUVÉ - abort")
    sys.exit(2)

# Ajouter le marker pour rendre idempotent
s = s.replace(MARK, '')  # nettoyer d'abord
if MARK not in s:
    # Ajouter le marker quelque part dans le code
    s = s[:500] + MARK + s[500:]

open(p, 'w', encoding='utf-8').write(s)
print(f"SHA256 post-patch: {hashlib.sha256(s.encode()).hexdigest()[:16]}")
print(f"TOTAL patches appliqués: {count}")
sys.exit(0)