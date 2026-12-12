import sys,re
SRC,DST=sys.argv[1],sys.argv[2]
s=open(SRC,encoding='utf-8').read()
marker='/*__PRO_FORCE__*/'
if marker in s:
    print("PRO_ALREADY_PATCHED"); sys.exit(0)
# LicenseLevel: community=0, edition=1, business=2. Force 2 (pro/business, tout debloque).
OLD='effectiveLicenseLevel=e=>{var n,i;return(i=(n=e.effective_version_level)!=null?n:e.version_level)!=null?i:0}'
if OLD not in s:
    print("PATTERN_NOT_FOUND"); sys.exit(2)
s=s.replace(OLD,'effectiveLicenseLevel=e=>2'+marker,1)
open(DST,'w',encoding='utf-8').write(s)
print("OK forced effectiveLicenseLevel=2 (business/pro)")
