#!/bin/zsh
# 回路図 → 並び替え → 基板 をまとめて作る。引数=作業用フォルダ
set -e; cd "$(dirname "$0")/.."; W=$1; K=/Applications/KiCad/KiCad.app/Contents; PY=$K/Frameworks/Python.framework/Versions/Current/bin/python3; CLI=$K/MacOS/kicad-cli
$CLI sch export netlist linux-pc.kicad_sch -o $W/net.net >/dev/null 2>&1
if [[ $2 == swap ]]; then
  $PY tools/place.py $W/net.net $W/x.kicad_pcb --swap 2>&1 | grep -v assert; python3 tools/design.py; $CLI sch export netlist linux-pc.kicad_sch -o $W/net.net >/dev/null 2>&1
fi
run() { "$PY" -X faulthandler "$@" >$W/place.log 2>&1 || { grep -v '^$' $W/place.log | tail -15; exit 1; }; grep -v 'assert ""traits' $W/place.log | tail -3; }
run tools/place.py $W/net.net $W/placed.kicad_pcb
run tools/finish.py $W/placed.kicad_pcb linux-pc.kicad_pcb
