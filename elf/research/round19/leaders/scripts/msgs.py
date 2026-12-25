import json,sys,re
def walk(m,d=0):
    c=m.get('content') or m.get('rawMarkdown') or ''
    print('  '*d+'['+str(m.get('authorName') or m.get('author'))+' | '+str(m.get('postDate',''))[:16]+' | v'+str(m.get('votes'))+']')
    for ln in c.splitlines():
        if ln.strip(): print('  '*d+'  '+ln[:1500])
    for r in m.get('replies',[]) or []: walk(r,d+1)
for f in sys.argv[1:]:
    j=json.load(open(f)); print('=====',f, list(j.keys()) if isinstance(j,dict) else '')
    for m in j.get('messages',[]): walk(m)
