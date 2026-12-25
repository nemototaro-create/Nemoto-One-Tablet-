"""配線範囲にある(あとで動かさない)部品の位置を記録する。使い方: python3 freeze.py 基板"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ddrlib import *
b = p.LoadBoard(sys.argv[1]); o = {}
for f in b.GetFootprints():
    r, x, y = f.GetReference(), mmx(f.GetPosition().x), mmx(f.GetPosition().y)
    if r in MOVE or r in ('R301', 'LCD1', 'BT1', 'U1', 'U301') or r.startswith(('RN30', 'H', 'J', 'FID', 'MK', 'LS', 'SW')): continue
    o[r] = [round(x, 4), round(y, 4), f.GetOrientationDegrees(), 'B' if f.IsFlipped() else 'F']
json.dump(o, open(HERE + '/tools/route/frozen.json', 'w'), indent=0); print('固定', len(o), sorted(o))
