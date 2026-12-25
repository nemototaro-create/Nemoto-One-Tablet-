// 画面の見本(1024×600、合成)。osascript -l JavaScript tools/screen.js 出力.bmp
ObjC.import('AppKit');
function run(a) {
  let ox = 0; const PXW = 1024, PXH = 600, W = 819.2, H = 480, b = $.NSBitmapImageRep.alloc.initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBytesPerRowBitsPerPixel(null, PXW, PXH, 8, 4, true, false, $.NSDeviceRGBColorSpace, 0, 0);
  $.NSGraphicsContext.setCurrentContext($.NSGraphicsContext.graphicsContextWithBitmapImageRep(b));
  const scale = $.NSAffineTransform.transform; scale.scaleBy(1.25); scale.concat;
  const C = h => $.NSColor.colorWithDeviceRedGreenBlueAlpha(parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255, 1);
  const rect = (x, y, w, h, c) => { C(c).setFill; $.NSRectFill($.NSMakeRect(x + ox, H - y - h, w, h)); };
  const rr = (x, y, w, h, r, c) => { C(c).setFill; $.NSBezierPath.bezierPathWithRoundedRectXRadiusYRadius($.NSMakeRect(x + ox, H - y - h, w, h), r, r).fill; };
  const oval = (x, y, r, c) => rr(x - r, y - r, 2 * r, 2 * r, r, c);
  const path = (p, c, w) => { const q = $.NSBezierPath.bezierPath; p.forEach((v, i) => i ? q.lineToPoint($.NSMakePoint(v[0] + ox, H - v[1])) : q.moveToPoint($.NSMakePoint(v[0] + ox, H - v[1]))); if (w) { q.lineWidth = w; q.lineCapStyle = 1; q.lineJoinStyle = 1; C(c).setStroke; q.stroke; } else { q.closePath; C(c).setFill; q.fill; } };
  const text = (s, x, y, size, c, font, al) => { const f = $.NSFont.fontWithNameSize(font || 'HiraginoSans-W5', size), d = $.NSDictionary.dictionaryWithObjectsForKeys($([f, C(c)]), $(['NSFont', 'NSColor'])), t = $(s), w = t.sizeWithAttributes(d); t.drawAtPointWithAttributes($.NSMakePoint(x - (al === 'c' ? w.width / 2 : al === 'r' ? w.width : 0), H - y - w.height), d); };
  // 壁紙: 海の色の波
  rect(0, 0, W, H, '101c48'); [[230, 26, 0, '16265a'], [300, 30, 2, '1c306c'], [380, 26, 4, '24407e']].forEach(([y0, amp, ph, c]) => { const q = []; for (let x = 0; x <= W + 8; x += 8) q.push([x, y0 + amp * Math.sin(x / 130 + ph)]); path(q.concat([[W, H], [0, H]]), c); }); rect(0, 430, W, 50, '101830');
  // 上の帯
  rect(0, 0, W, 44, '080c20'); const mv = $.NSAffineTransform.transform; mv.translateXByYBy(9.6, 0); mv.concat;
  path([[18, 9], [38, 9]], 'f8d020', 4); path([[28, 9], [28, 24]], 'f8d020', 4); path([[28, 24], [28, 33]], 'f8d020', 2); path([[28, 22], [21, 28], [21, 33]], 'f8d020', 2); path([[28, 22], [35, 28], [35, 33]], 'f8d020', 2);
  text('NEMOTO ONE', 50, 8, 21, 'f8d020', 'Futura-Medium'); text('Linux', 400, 7, 22, 'f0f4ff', 'Futura-Medium', 'c'); text('12:25', 784, 7, 23, 'f0f4ff', 'Futura-Medium', 'r');
  // アイコン
  const X = [33, 187, 340, 493, 647], y = 74, S = 120, at = i => ox = i < 0 ? 0 : X[i] - [64, 248, 340, 432, 616][i];
  ['202430', 'c83048', '8848c8', '2888d8', '58687c'].forEach((c, i) => rr(X[i], y, S, S, 24, c)); ['端末', 'ゲーム', '音楽', '写真', '設定'].forEach((s, i) => text(s, X[i] + S / 2, y + S + 6, 21, 'ffffff', 'HiraginoSans-W6', 'c'));
  at(0); path([[92, 108], [118, 134], [92, 160]], '50f090', 9); path([[126, 162], [158, 162]], '50f090', 9);
  at(1); rr(266, 110, 84, 50, 25, 'ffffff'); oval(280, 150, 17, 'ffffff'); oval(336, 150, 17, 'ffffff'); rect(279, 124, 7, 23, 'c83048'); rect(271, 132, 23, 7, 'c83048'); oval(328, 128, 5, 'c83048'); oval(338, 137, 5, 'c83048'); oval(318, 137, 5, 'c83048'); oval(328, 146, 5, 'c83048');
  at(2); path([[383, 158], [383, 104], [424, 96], [424, 150]], 'ffffff', 8); path([[383, 108], [424, 100]], 'ffffff', 15); oval(371, 160, 15, 'ffffff'); oval(412, 152, 15, 'ffffff');
  at(3); rr(452, 98, 80, 72, 8, 'ffffff'); rect(459, 105, 66, 58, '78c0f0'); oval(507, 121, 8, 'f8d020'); path([[459, 163], [459, 148], [479, 124], [498, 146], [508, 137], [525, 155], [525, 163]], '208050');
  at(4); for (let k = 0; k < 8; k++) { const t = k * Math.PI / 4; path([[676 + 24 * Math.cos(t), 134 + 24 * Math.sin(t)], [676 + 38 * Math.cos(t), 134 + 38 * Math.sin(t)]], 'ffffff', 15); } oval(676, 134, 30, 'ffffff'); oval(676, 134, 13, '58687c'); at(-1);
  // 無線の印
  [[1, 'f0f4ff'], [.62, 'f0f4ff'], [.24, 'f0f4ff']].forEach(([k, c]) => { const q = []; for (let a = -45; a <= 45; a += 9) q.push([694 + 20 * k * Math.sin(a * Math.PI / 180), 32 - 20 * k * Math.cos(a * Math.PI / 180)]); path(q, c, k > .3 ? 3.5 : 6); });
  // 電池の印
  rr(632, 13, 38, 19, 5, 'f0f4ff'); rr(634.5, 15.5, 33, 14, 3, '080c20'); rr(636.5, 17.5, 23, 10, 2, '50f090'); rect(670, 18, 3.5, 9, 'f0f4ff');
  // 端末の窓
  rr(40, 262, 720, 152, 10, '080c14'); rr(40, 262, 720, 30, 10, '303848'); rect(40, 278, 720, 14, '303848'); ['f06058', 'f0b838', '40c050'].forEach((c, i) => oval(60 + i * 20, 277, 6, c)); text('端末', 400, 266, 15, 'd0d8e8', 'HiraginoSans-W5', 'c');
  text('root@nemoto-one:~# uname -m', 58, 300, 19, '50f090', 'Menlo-Bold'); text('armv7l', 58, 325, 19, 'e0e8f0', 'Menlo-Bold'); text('root@nemoto-one:~# cat /sys/class/graphics/fb0/virtual_size', 58, 350, 19, '50f090', 'Menlo-Bold'); text('1024,600', 58, 375, 19, 'e0e8f0', 'Menlo-Bold');
  text('NEMOTO ONE', 400, 438, 20, 'a8b8e0', 'HiraginoSans-W5', 'c');
  $.NSGraphicsContext.currentContext.flushGraphics;
  b.representationUsingTypeProperties($.NSBitmapImageFileTypeBMP, $()).writeToFileAtomically(a[0], true);
  if (a[1]) b.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $()).writeToFileAtomically(a[1], true);
  return 'ok';
}
