#!/bin/zsh
# 回路図の自動検査・PDF・接続一覧をまとめて出す。引数=出力先フォルダ
cd "$(dirname "$0")/.."; CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli; W=$1
$CLI sch erc linux-pc.kicad_sch --format json --severity-all -o $W/erc.json >$W/erc.log 2>&1 &
$CLI sch export netlist linux-pc.kicad_sch -o $W/net.net >$W/net.log 2>&1 &
$CLI sch export pdf linux-pc.kicad_sch -o $W/sch.pdf >$W/pdf.log 2>&1 &
wait
python3 - $W/erc.json <<'P'
import json, sys
from collections import Counter
d = json.load(open(sys.argv[1])); v = [(x['severity'], x['type'], s['path'], x['description'], [i['description'] for i in x['items']][:2]) for s in d['sheets'] for x in s['violations']]
print('ERC:', Counter(x[:2] for x in v) or '指摘なし')
for x in v[:25]: print('  ', *x)
P
