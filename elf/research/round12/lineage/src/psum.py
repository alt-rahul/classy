# Summarise tw_lin logs: emitted lineages (LIN) and quench landings (Q) by excess and Jaccard to the start.
import sys, re, collections
for fn in sys.argv[1:]:
    t = open(fn).read(); lin = collections.Counter(); land = collections.Counter(); Js = []
    for l in t.split('\n'):
        if not l.startswith('LAND'): continue
        m = re.search(r'ex (-?\d+) J ([\d.]+) .* (Q|E) ', l); ex, J, kind = int(m.group(1)), float(m.group(2)), m.group(3)
        if kind == 'Q': land[(ex, round(J, 1))] += 1
        if l.endswith('LIN'): lin[(ex, round(J, 1))] += 1; Js.append(J)
    m = re.search(r'-> (scored_\d+) (\d+) -> (\d+) .*cpu ([\d.]+)', t)
    print(fn.split('/')[-1], m.groups() if m else '', 'LIN', sum(lin.values()), dict(sorted(lin.items())), 'minJ %.3f' % min(Js) if Js else '', '| quench', dict(sorted(land.items())))
