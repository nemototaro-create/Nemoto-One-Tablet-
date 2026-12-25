"""つなげなかったコンデンサの場所を「避ける場所」に加える。引数: avoid.json ddr_parts.json 残りの行"""
import json, sys, os, re
a = json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}; d = json.load(open(sys.argv[2])); L = sorted(set(re.findall(r'(?:P|VR)_(C\d+)', sys.argv[3])))
for c in L: a.setdefault(c, []).append(d[c][:2])
json.dump(a, open(sys.argv[1], 'w')); print('場所を変える', L)
