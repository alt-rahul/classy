# cross-check programs with the repo's own referee (function text taken from kaggle/runner.py, not imported as a module)
import ast, json, csv, sys
src=open('/home/user/classy/elf/kaggle/runner.py').read(); t=ast.parse(src)
fn=[n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='referee'][0]
ns={'json':json}; exec(compile(ast.Module([fn],[]),'referee','exec'),ns)
csv.field_size_limit(10**9)
P={r['id']:r for r in csv.DictReader(open('/home/user/classy/elf/data/puzzles.csv'))}
for e in json.load(open(sys.argv[1])):
    r=P[e['id']]; err=ns['referee'](json.loads(r['starting_values']),json.loads(r['targets']),int(r['value_limit']),e['prog'],int(r['registers']))
    print(e['id'],e['tag'],len(e['prog']),'referee:',err or 'OK')
