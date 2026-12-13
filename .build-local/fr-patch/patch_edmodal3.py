#!/usr/bin/env python3
# patch_edmodal3.py - coupe DEFINITIVEMENT la modale Upgrade Lite/Pro (Ee) sur EditionsConfirm-Dm7vBJ7n.js
# Cible le gate bas (Le -> Ee) + le open:!0 auto de Oe qui ecrase open:!1.
import sys, hashlib
p=sys.argv[1]; s=open(p,encoding='utf-8').read(); orig=s
MARK="__PRO_LE__"
if MARK in s: print("DEJA PATCH (le)"); sys.exit(0)
n=0
def rep(a,b):
    global s,n
    c=s.count(a)
    if c: s=s.replace(a,b); n+=c
# 1. gate Le -> Ee (Lite/Pro + champ licence + ACTIVATE) : force !1
rep('([x.None,x.Expired].includes(j)||o||s)&&!t&&','!1/*__PRO_LE__*/&&')
# 2. Oe construit a avec open:!0 (ecrase open:!1 de Pe) -> open:!1
rep('let a=L(k({},o),{open:!0,onCancel:c,onOk:l})','let a=L(k({},o),{open:!1,onCancel:c,onOk:l})/*__PRO_LE__*/')
if s==orig: print("AUCUN PATTERN - abort"); sys.exit(2)
open(p,'w',encoding='utf-8').write(s)
print(f"replacements: {n}")
print("sha256 post:", hashlib.sha256(s.encode()).hexdigest()[:16])
