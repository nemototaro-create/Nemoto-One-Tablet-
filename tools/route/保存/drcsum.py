import json, sys
from collections import defaultdict
d = json.load(open(sys.argv[1])); ex = defaultdict(list)
for key in ('violations', 'schematic_parity'):
    for v in d.get(key, []): ex[(key, v['severity'], v['type'])].append((v['description'][:90], [i['description'][:60]+' @%.2f,%.2f'%(i['pos']['x']-50,i['pos']['y']-50) for i in v['items']][:2]))
print('未配線', len(d['unconnected_items']))
for q, l in sorted(ex.items(), key=lambda x: -len(x[1])):
    print(len(l), q)
    for e in l[:int(sys.argv[2]) if len(sys.argv)>2 else 4]: print('     ', e)
