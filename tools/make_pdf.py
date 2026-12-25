"""マークダウンを PDF にする。 python3 tools/make_pdf.py 確認資料.md 確認資料.pdf  (Google Chrome を使う)"""
import sys, re, html, os, time, subprocess, tempfile, pathlib
src, out = sys.argv[1:3]; base = pathlib.Path(src).resolve().parent
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', r'<figure><img src="\2" alt="\1"></figure>', t); t = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'<a href="\2">\1</a>', t)
    t = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t); t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t); return re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
o, L, i = [], open(src, encoding='utf-8').read().split('\n'), 0
while i < len(L):
    s = L[i]
    if m := re.match(r'(#+) (.*)', s): o.append(f'<h{len(m[1])}>{inline(m[2])}</h{len(m[1])}>'); i += 1
    elif s.startswith('|'):
        T = []
        while i < len(L) and L[i].startswith('|'): T.append([c.strip() for c in L[i].strip().strip('|').split('|')] if L[i].strip() != '|' else []); i += 1
        n = len(T[0]); al = ['right' if c.endswith(':') and not c.startswith(':') else 'center' if c.endswith(':') else 'left' for c in T[1]]
        row = lambda r, k: '<tr>' + ''.join(f'<{k} style="text-align:{al[j]}">{inline(r[j]) if j < len(r) else ""}</{k}>' for j in range(n)) + '</tr>'
        o.append(f'<table class="c{n}{" rec" if T[0][-1] == "記入欄" else ""}"><thead>{row(T[0], "th")}</thead><tbody>{"".join(row(r, "td") for r in T[2:])}</tbody></table>')
    elif re.match(r'(\d+\.|-) ', s):
        k = 'ul' if s[0] == '-' else 'ol'; I = []
        while i < len(L) and re.match(r'(\d+\.|-) ', L[i]): I.append('<li>' + inline(re.sub(r'^(\d+\.|-) ', '', L[i])) + '</li>'); i += 1
        o.append(f'<{k}>{"".join(I)}</{k}>')
    elif s.strip(): o.append(f'<p>{inline(s)}</p>'); i += 1
    else: i += 1
css = '''@page{size:A4;margin:14mm 13mm 15mm}body{font:9.6pt/1.6 "Hiragino Sans",sans-serif;color:#1b1b1b;margin:0}h1{font-size:17pt;line-height:1.35;margin:0 0 6pt}h2{font-size:13pt;margin:16pt 0 5pt;border-bottom:1.2pt solid #1f3b57;padding-bottom:2pt;break-after:avoid}h3{font-size:10.8pt;margin:12pt 0 4pt;break-after:avoid}
p{margin:4pt 0}ul,ol{margin:4pt 0;padding-left:18pt}table{border-collapse:collapse;width:100%;margin:5pt 0 8pt;font-size:8.6pt;line-height:1.5}th{background:#1f3b57;color:#fff;font-weight:600}th,td{border:.5pt solid #b9c2cc;padding:3pt 5pt;vertical-align:top}tr{break-inside:avoid}thead{display:table-header-group}
.c4 th:first-child,.c4 td:first-child{width:9%;white-space:nowrap}.c4 th:nth-child(2){width:19%}.c4 th:nth-child(3){width:40%}.c2 th:first-child{width:32%}.rec td{height:24pt}figure{margin:6pt 0;break-inside:avoid}img{max-width:100%}code{font:8.6pt Menlo,monospace;background:#eef1f4;padding:0 2pt;border-radius:2pt}a{color:#1f4f8a;text-decoration:none}'''
title = re.sub(r'^# ', '', L[0])
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    p = pathlib.Path(d) / 'a.html'; p.write_text(f'<!doctype html><html lang="ja"><meta charset="utf-8"><title>{title}</title><base href="{base.as_uri()}/"><style>{css}</style><body>{"".join(o)}</body></html>', encoding='utf-8')
    if os.path.exists(out): os.remove(out)
    q = subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--headless=new', '--disable-gpu', '--no-first-run', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--use-mock-keychain', '--password-store=basic', f'--user-data-dir={d}/prof', '--no-pdf-header-footer', f'--print-to-pdf={os.path.abspath(out)}', p.as_uri()], stderr=subprocess.DEVNULL)
    # PDF を書き終えても Chrome が終わらないことがあるので、大きさが変わらなくなったら自分で起動した分だけを止める
    last = -1
    for _ in range(80):
        time.sleep(.5); now = os.path.getsize(out) if os.path.exists(out) else -1
        if now > 0 and now == last: break
        last = now
    q.terminate(); q.wait(10); time.sleep(.5)
print(out, os.path.getsize(out))
