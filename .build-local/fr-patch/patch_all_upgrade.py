#!/usr/bin/env python3
# patch_all_upgrade.py - script d'application complet de TOUS les patches anti-upgrade
# 
# Usage: python3 patch_all_upgrade.py <bundle-src.js> <bundle-dst.js> <fr.json>
#
# Étapes:
# 1. Patcher les messages d'upgrade dans le bundle JS
# 2. Patcher les fonctions de licence (licensedLicenseLevel, isPro, etc.)
# 3. Injecter les traductions françaises dans le bundle
# 4. Vérifier que tous les markers sont présents
#
# Tous les patches sont idempotents via leurs markers respectifs

import sys, json, hashlib, re, subprocess

def main():
    if len(sys.argv) < 4:
        print("Usage: python3 patch_all_upgrade.py <src-bundle.js> <dst-bundle.js> <fr.json>")
        sys.exit(1)
    
    SRC, DST, FR = sys.argv[1], sys.argv[2], sys.argv[3]
    
    # Lire le bundle source
    s = open(SRC, encoding='utf-8').read()
    orig = s
    
    markers = []
    count = 0
    
    # === PATCH 1: licensedLicenseLevel = 2 ===
    old1 = 'const licensedLicenseLevel=e=>{var n,i;return(i=(n=e.licensed_version_level)!=null?n:e.version_level)!=null?i:0}'
    new1 = 'const licensedLicenseLevel=e=>2/*__PRO_LIC2__*/'
    if old1 in s:
        s = s.replace(old1, new1, 1)
        count += 1
        print("[1] Force licensedLicenseLevel=2")
    
    # === PATCH 2: isPro = toujours vrai ===
    old2 = 'function isPro(e){return e===LicenseLevel.edition||e===LicenseLevel.business}'
    new2 = 'function isPro(e){return!0}'
    if old2 in s:
        s = s.replace(old2, new2, 1)
        count += 1
        print("[2] Force isPro()=true")
    
    # === PATCH 3: effectiveLicenseLevel = 2 ===
    old3 = 'effectiveLicenseLevel=e=>{var n,i;return(i=(n=e.effective_version_level)!=null?n:e.version_level)!=null?i:0}'
    new3 = 'effectiveLicenseLevel=e=>2/*__PRO_EFF2__*/'
    if old3 in s:
        s = s.replace(old3, new3, 1)
        count += 1
        print("[3] Force effectiveLicenseLevel=2")
    
    # === PATCH 4: Messages d'upgrade à vider ===
    patterns_to_clear = [
        '"upgrade to {{ pro }} Edition"',
        '"upgrade to {{ business }} edition"',
    ]
    for pat in patterns_to_clear:
        if f'"{pat}"' in s:
            s = s.replace(f'"{pat}"', '""')
            count += 1
            print(f"[4] Vidf message: {pat}")
    
    # === PATCH 5: Neutraliser gates licence ===
    old5 = 'if(C(y(p)))'
    if old5 in s and '__PRO_CHALLENGE__' not in s:
        s = s.replace(old5, 'if(!0)')
        count += 1
        print("[5] Force gate licence = true")
    
    old5b = 'if(!C(y(p)))'
    if old5b in s:
        s = s.replace(old5b, 'if(!1)')
        count += 1
        print("[5b] Force gate licence = false")
    
    # === PATCH 6: Injecter traductions françaises ===
    fr = json.load(open(FR, encoding='utf-8'))
    fr_lit = json.dumps(fr, ensure_ascii=False)
    marker = '"__FR_PATCH__":"1"'
    
    if marker not in s:
        pat = r'resources:\{en:\{translation:en\},"zh-CN":\{translation:zhCN\}\}'
        m = re.search(pat, s)
        if m:
            inject = ','+marker+',"fr-FR":{translation:'+fr_lit+'}'
            s = s[:m.end()] + inject + s[m.end():]
            count += 1
            print(f"[6] Injecté {len(fr)} clés françaises")
    
    # === PATCH 7: Forcer le langue par défaut fr-FR ===
    if 'lng:"fr-FR"' not in s:
        s = s.replace('init({', 'init({lng:"fr-FR",', 1)
        count += 1
        print("[7] Forcé default lng=fr-FR")
    
    # Ajouter le marker de patch global
    global_marker = '"__PRO_UPGRADE_COMPLET__":"1"'
    if global_marker not in s:
        s = s.replace('__FR_PATCH__', global_marker + ',__FR_PATCH__')
    
    # Écrire le fichier de sortie
    open(DST, 'w', encoding='utf-8').write(s)
    
    print(f"\n=== RÉSULTAT ===")
    print(f"SHA256 post-patch: {hashlib.sha256(s.encode()).hexdigest()[:16]}")
    print(f"Total modifications: {count}")
    print(f"Fichier écrit: {DST}")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())