#!/bin/zsh
# 基板の自動検査と3D画像。引数=出力先
cd "$(dirname "$0")/.."; CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli; W=$1
$CLI pcb drc linux-pc.kicad_pcb --format json --severity-all --schematic-parity -o $W/drc.json >$W/drc.log 2>&1 &
$CLI pcb render linux-pc.kicad_pcb -o $W/top.png --side top -w 2000 --height 1650 --zoom 1.0 --background opaque >/dev/null 2>&1 &
$CLI pcb render linux-pc.kicad_pcb -o $W/bottom.png --side bottom -w 2000 --height 1650 --zoom 1.0 --background opaque >/dev/null 2>&1 &
wait
python3 - $W/drc.json <<'P'
import json, sys
from collections import Counter, defaultdict
d = json.load(open(sys.argv[1])); ex = defaultdict(list)
for key in ('violations', 'schematic_parity'):
    for v in d.get(key, []): ex[(key, v['severity'], v['type'])].append((v['description'][:80], [i['description'][:70] for i in v['items']][:2]))
print('未配線', len(d['unconnected_items']))
for q, l in sorted(ex.items(), key=lambda x: -len(x[1])):
    print(len(l), q)
    for e in l[:5]: print('     ', e)
P
