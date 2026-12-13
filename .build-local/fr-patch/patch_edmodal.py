#!/usr/bin/env python3
# patch_edmodal.py - Coupe DEFINITIVEMENT la modale "Upgrade License" (composant Pe/Oe)
# Chunk: EditionsConfirm-Dm7vBJ7n.js (overlay-web/static/assets)
# 3 forces idempotentes:
#   open:!!o.open        -> open:!1            (modale jamais visible, quel que soit l'appel)
#   j=...(is-pro)         -> j=!0              (toujours reconnu Pro)
#   A=...(show-upgrade)   -> A=!1             (jamais "upgrade/timeout requis")
import sys, hashlib
p=sys.argv[1]; s=open(p,encoding='utf-8').read(); orig=s
MARK="__PRO_MODAL2__"
if MARK in s: print("DEJA PATCH (modal2)"); sys.exit(0)
n=0
def rep(a,b):
    global s,n
    c=s.count(a)
    if c: s=s.replace(a,b); n+=c
rep('open:!!o.open','open:!1/*__PRO_MODAL2__*/')
rep('j=u.useMemo(()=>!s&&a!==z.community&&c.state===x.Approved,[c,s])','j=u.useMemo(()=>!0,[c,s])/*__PRO_MODAL2__*/')
rep('A=u.useMemo(()=>([x.Rejected,x.Revoked,x.Revoking,x.VerifyFailed].includes(c.state)||c.state!==x.None&&c.timeout)&&!p,[c.state,c.timeout,p])','A=u.useMemo(()=>!1,[c.state,c.timeout,p])/*__PRO_MODAL2__*/')
if s==orig: print("AUCUN PATTERN - abort"); sys.exit(2)
open(p,'w',encoding='utf-8').write(s)
print(f"replacements: {n}")
print("sha256 post:", hashlib.sha256(s.encode()).hexdigest()[:16])
