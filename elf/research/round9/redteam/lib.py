import json,csv,collections,math,sys
csv.field_size_limit(10**9)
R='/home/user/classy/elf'
fam=json.load(open(R+'/research/round4/beyond/fam.json'))
class P: pass
def load(which='scored'):
    out=[]
    fn={'scored':'puzzles.csv','practice':'practice_puzzles.csv'}[which]
    for r in csv.DictReader(open(R+'/data/'+fn)):
        p=P();p.id=r['id'];p.sv=json.loads(r['starting_values']);p.t=json.loads(r['targets']);p.limit=int(r['value_limit'])
        p.fam=r.get('family') or fam.get(p.id);p.tier=r.get('design_tier');out.append(p)
    return out
