#!/bin/zsh
# メモリ周りのコンデンサを置き、つなぐ。つなげない部品は場所を変えて、全部つながるまで繰り返す。引数: 基板 作業フォルダ 配線プログラム
cd "$(dirname "$0")/../.."; PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3; B=$1; W=$2; R=$3; rm -f $W/avoid.json
for k in {1..8}; do
  $PY tools/route/caps.py $B $W/avoid.json 2>&1 | grep -v traits | cut -c1-200; $PY tools/route/post.py export $B $W/post.txt 2>&1 | grep -v traits
  $R $W/post.txt $W/post.out 22 $k > $W/post.log 2>&1 & P=$!; (sleep 40; kill $P 2>/dev/null) & wait $P 2>/dev/null; L=$(tail -1 $W/post.log); echo "$k 回目 $L"
  if [[ "$L" == "残り:" ]]; then $PY tools/route/post.py save $B $W/post.txt $W/post.out 2>&1 | grep -v traits; exit 0; fi
  python3 tools/route/avoid.py $W/avoid.json tools/ddr_parts.json "$L"
done; echo つなぎ切れない; exit 1
