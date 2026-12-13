#!/usr/bin/env python3
# patch_captcha.py - debloque le gate Pro de l'Anti-Bot "Switch to Local Challenge"
# Chunk: CaptchaLogs-DMHBIIYv.js (overlay-web/static/assets)
# Gate = C(y(p)) (fonctions licence du main). Si faux -> ouvre modale "Upgrade License" (EditionsConfirm).
# Force: onOk if(C(y(p))) -> if(!0) ; 3 guards if(!C(y(p))) -> if(!1) (jamais bloquer les changes).
# Idempotent via marker __PRO_CHALLENGE__. A executer EN ROOT (fichiers overlay root).
import sys, hashlib
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
orig = s
MARK = "__PRO_CHALLENGE__"
if MARK in s:
    print("DEJA PATCH (marker present)"); sys.exit(0)
n1 = s.count("if(C(y(p)))")
s = s.replace("if(C(y(p)))", "if(!0)/*__PRO_CHALLENGE__*/")
n2 = s.count("if(!C(y(p)))")
s = s.replace("if(!C(y(p)))", "if(!1)/*__PRO_CHALLENGE__*/")
if s == orig:
    print("AUCUN PATTERN TROUVE - abort"); sys.exit(2)
open(p,'w',encoding='utf-8').write(s)
print(f"onOk if(C(y(p))) remplace: {n1}   guards if(!C(y(p))) remplace: {n2}")
print("sha256 post:", hashlib.sha256(s.encode()).hexdigest()[:16])
