#!/usr/bin/env python3
# patch_pro_full.py — force SafeLine à "Pro + 100% débloqué" sans licence,
# sans connexion Chaitin. Patcher 2 fichiers du bundle Vite (overlay read-only).
#
# Usage:
#   patch_pro_full.py main <src-main.js> <dst-main.js>
#   patch_pro_full.py ed   <src-ed.js>   <dst-ed.js>
#
# 3 patches idempotents (markers):
#   1. main: mergeLicensePollingStatus return -> {state:"valid", level=2, prompt="none"}
#   2. main: licensedLicenseLevel -> const x=e=>2
#   3. ed:   auto-open modale (h((a===z.community||c.state===x.Rejected)&&f)) -> h(!1)
import sys,re
def patch_main(src,dst):
    s=open(src,encoding='utf-8').read()
    done=True
    # 1. reducer
    old='{state:a,expired_at:i,days_until_expiry:n.days_until_expiry,license_expiry_phase:n.license_expiry_phase,prompt_type:n.prompt_type,river_disconnected_duration:n.river_disconnected_duration,authorization:n.authorization,version_level:h!=null?h:e.version_level,licensed_version_level:(_=h!=null?h:e.licensed_version_level)!=null?_:e.version_level,effective_version_level:(P=p!=null?p:e.effective_version_level)!=null?P:e.version_level}'
    new='{__PRO_REDUCE__:1,state:"valid",expired_at:void 0,days_until_expiry:0,license_expiry_phase:"none",prompt_type:"none",river_disconnected_duration:0,authorization:n.authorization,version_level:2,licensed_version_level:2,effective_version_level:2,edition:2,licensed_edition:2,effective_edition:2}'
    if old in s: s=s.replace(old,new,1); print("  [1] reducer FORCED valid/pro")
    else:
        if "__PRO_REDUCE__" in s: print("  [1] reducer déjà patché")
        else: print("  [1] reducer pattern NON trouvé (version différente)"); done=False
    # 2. licensedLicenseLevel
    old2='const licensedLicenseLevel=e=>{var n,i;return(i=(n=e.licensed_version_level)!=null?n:e.version_level)!=null?i:0}'
    if old2 in s: s=s.replace(old2,'const licensedLicenseLevel=e=>2/*__PRO_LIC__*/',1); print("  [2] licensedLicenseLevel FORCED 2")
    elif "__PRO_LIC__" in s: print("  [2] licensedLicenseLevel déjà patché")
    else: print("  [2] licensedLicenseLevel NON trouvé (déjà =2?)"); done=False
    open(dst,'w',encoding='utf-8').write(s)
    return done
def patch_ed(src,dst):
    s=open(src,encoding='utf-8').read()
    old='h((a===z.community||c.state===x.Rejected)&&f)'
    if old in s: s=s.replace(old,'h(!1)/*__PRO_MODAL__*/',s.count(old)); print("  [3] auto-modal COUPÉ")
    elif "__PRO_MODAL__" in s: print("  [3] auto-modal déjà coupé")
    else: print("  [3] auto-open pattern NON trouvé"); return False
    open(dst,'w',encoding='utf-8').write(s)
    return True
if __name__=='__main__':
    ok = patch_main(*sys.argv[2:4]) if sys.argv[1]=='main' else patch_ed(*sys.argv[2:4])
    sys.exit(0 if ok else 1)
