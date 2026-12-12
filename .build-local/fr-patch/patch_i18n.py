import sys,json,re
SRC,DST,FR=sys.argv[1],sys.argv[2],sys.argv[3]
s=open(SRC,encoding='utf-8').read()
fr=json.load(open(FR,encoding='utf-8'))
fr_lit=json.dumps(fr,ensure_ascii=False)  # JSON object = valid JS
marker='"__FR_PATCH__":"1"'
if marker in s:
    print("ALREADY_PATCHED"); sys.exit(0)
pat=r'resources:\{en:\{translation:en\},"zh-CN":\{translation:zhCN\}\}'
m=re.search(pat,s)
if not m:
    print("PATTERN_NOT_FOUND"); sys.exit(2)
# inject fr-FR + marker inside the resources map, after zh-CN block
inject=','+marker+',"fr-FR":{translation:'+fr_lit+'}'
s=s[:m.end()]+inject+s[m.end():]
# force default language fr-FR (fallbackLng stays "en" => missing keys fall back to EN)
if 'lng:"fr-FR"' not in s:
    s=s.replace('init({','init({lng:"fr-FR",',1)
open(DST,'w',encoding='utf-8').write(s)
print("OK injected fr-FR (%d keys), lng=fr-FR, fallbackLng=en"%(len(fr)))
