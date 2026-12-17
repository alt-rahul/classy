import sys
t = open(sys.argv[1]).read(); lim = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
for c in t.split('#### [')[1:]:
    if c.startswith('markdown'): print(c[9:9+lim]); print('-----')
    else: print('[code %d chars] %s' % (len(c), c[5:160].replace('\n', ' | ')))
