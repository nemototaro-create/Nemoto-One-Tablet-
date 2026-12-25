// ───── 長さ合わせ: 線の途中に折り返しを足して、組の中の遅れをそろえる ─────
static double PS[3] = {6.14, 6.89, 6.14}, PSV = 7.0, ZL[3] = {0, .70, 1.53};   // 1mm あたりの遅れ(ps)、ビアの遅れ、各層の深さ(mm)
static double fanD[MAXN]; // 差動の組の、端子からの引き出し部分の遅れ
static double delayOf(int n) { double d = fanD[n]; int A = NX * NY;
  for (int i = 1; i < path[n].n; i++) { int a = path[n].c[i-1], b = path[n].c[i]; if (a < 0) continue; if (b < 0) { d += 1.0 * 6.14; continue; } // 直列抵抗の長さ 1mm
    int la = a / A, lb = b / A, ra = a % A, rb = b % A; if (la != lb) d += fabs(ZL[la] - ZL[lb]) * PSV; else d += hypot(ra % NX - rb % NX, ra / NX - rb / NX) * G * PS[la]; }
  return d; }
typedef struct { int n; double lo, hi, ex; } TM; static TM tg[8][64]; static int tn[8];
static int freeCell(int n, int k, int strict) { int r = k % (NX * NY), x = r % NX, y = r / NX; if (x < 8 || y < 8 || x > NX - 9 || y > NY - 9 || zone[r]) return 0; if (N[n].kind == 1) return !ownP[k] && !oP[k]; return !ownT[k] && !oT[k] && !(strict && oH[k]); }
static double bump(int n, double need, int strict) { int A = NX * NY, pr = N[n].kind == 1; double lim = pr ? .62 : strict ? .42 : .30; Vec *v = &path[n]; static int buf[2000], best[2000]; int bn = 0, bi = 0, bj = 0; double bg = 0;
  for (int i = 4; i + 8 < v->n; i++) { int a = v->c[i-1], b = v->c[i]; if (a < 0 || b < 0 || a / A != b / A || zone[b % A]) continue; int l = b / A, dx = b % A % NX - a % A % NX, dy = b % A / NX - a % A / NX, d = -1; for (int u = 0; u < 8; u++) if (DX[u] == dx && DY[u] == dy) d = u; if (d < 0) continue;
    double ud = (d & 1) ? 1.41421356 : 1; int C = pr ? 4 : 2; if (d & 1) C = pr ? 4 : 2; int leg = (int)ceil((pr ? .66 : lim + .02) / G / ud); // 上りと下りの線の間隔
    for (int s = -1; s <= 1; s += 2) { int h = (d + s + 8) % 8, e = (d + 2 * s + 8) % 8, hd = (d - s + 8) % 8, ed = (d - 2 * s + 8) % 8; double uh = (h & 1) ? 1.41421356 : 1; int cc = (d & 1) ? C : C; // 45度の角の大きさ(歩数)
      // d が斜めのとき h は縦横の向き。前に進む量は、h の歩数×(h の d 方向の成分)
      double adv = (d & 1) ? cc * uh / 1.41421356 / ud : cc; if (fabs(adv - round(adv)) > 1e-6) continue; int ad = (int)round(adv); int f = leg - ad; if (f < 1) f = 1; int H = 4 * ad + f; if (d & 1) { if ((cc & 1)) continue; }
      int ok = 1; for (int q = -2; q <= H + 1 && ok; q++) { if (i + q + 1 >= v->n || i + q < 0) { ok = 0; break; } int p = v->c[i+q], w = v->c[i+q+1]; if (p < 0 || w < 0 || p / A != l || w / A != l || zone[w % A] || w % A % NX - p % A % NX != dx || w % A / NX - p % A / NX != dy) ok = 0; } if (!ok) continue;
      double per = 2 * ud * G * PS[l], ch = (4 * cc * uh + f * ud - H * ud) * G * PS[l]; int m = (int)floor((need - ch) / per); if (m > 50) m = 50;
      for (; m >= 0; m--) { double gain = ch + per * m; if (gain < .15 || gain <= bg) break; int cx = b % A % NX, cy = b % A / NX, t = 0; int seq[7][2] = {{h, cc}, {e, m}, {h, cc}, {d, f}, {hd, cc}, {ed, m}, {hd, cc}}; ok = 1;
        for (int z = 0; z < 7 && ok; z++) for (int q = 0; q < seq[z][1]; q++) { cx += DX[seq[z][0]]; cy += DY[seq[z][0]]; if (cx < 1 || cy < 1 || cx >= NX - 1 || cy >= NY - 1) { ok = 0; break; } int k = ID(l, cy, cx); if (!freeCell(n, k, strict)) { ok = 0; break; } buf[t++] = k; }
        if (!ok) continue; if (buf[t-1] != v->c[i+H]) { ok = 0; break; }
        int near = (int)(lim / G) + 2; for (int j = 0; j < v->n && ok; j += 2) { if (v->c[j] < 0 || v->c[j] / A != l || (j >= i - 1 && j <= i + H + 1)) continue; int r = v->c[j] % A, X = r % NX, Y = r / NX; for (int q = 0; q < t; q++) { if (j < i && (i - j) * ud < near && q < near) continue; if (j > i + H && (j - i - H) * ud < near && t - q < near) continue; double wx = buf[q] % A % NX - X, wy = buf[q] % A / NX - Y; if ((wx * wx + wy * wy) * G * G < lim * lim - 1e-9) { ok = 0; break; } } }
        if (!ok) continue; bg = gain; bn = t; bi = i; bj = i + H; memcpy(best, buf, sizeof(int) * t); break; } } }
  if (!bn) return 0; Vec o = {0}; for (int j = 0; j <= bi; j++) push(&o, v->c[j]); for (int q = 0; q < bn; q++) push(&o, best[q]); for (int j = bj + 1; j < v->n; j++) push(&o, v->c[j]); double w0 = delayOf(n); free(v->c); *v = o; return delayOf(n) - w0; }
static void lift(int n, int down) { int so = slotOf[n], ep = endPad[n]; if (down) { stamp(n); return; } unstamp(n); if (so >= 0) { slotOf[n] = so; slotUse[so]++; } if (ep >= 0) { endPad[n] = ep; padUse[ep]++; } }
static int quiet; static double shortf[MAXN];
static int tune(void) { int miss = 0; for (int g = 0; g < 8; g++) if (tn[g]) { double T = 0; for (int i = 0; i < tn[g]; i++) { double d = delayOf(tg[g][i].n) + tg[g][i].ex; if (d > T) T = d; }
    for (int strict = 1; strict >= 0; strict--) for (int pass = 0; pass < 80; pass++) { int any = 0; for (int i = 0; i < tn[g]; i++) { int n = tg[g][i].n; double d = delayOf(n); if (d >= T + tg[g][i].lo) continue; lift(n, 0); double got = bump(n, T + tg[g][i].hi - d, strict); lift(n, 1); if (got > 0) any = 1; } if (!any) break; }
    if (quiet) { for (int i = 0; i < tn[g]; i++) { int n = tg[g][i].n; double d = delayOf(n) - T, e = d < tg[g][i].lo - 1e-6 ? tg[g][i].lo - d : d > tg[g][i].hi + .8 ? d - tg[g][i].hi : 0; shortf[n] = e; miss += e > 0; } continue; }
    printf("組 %d 目標 %.1f ps:", g, T); for (int i = 0; i < tn[g]; i++) { int n = tg[g][i].n; double d = delayOf(n) - T; int ok = d >= tg[g][i].lo - 1e-6 && d <= tg[g][i].hi + .8; miss += !ok; printf(" %s%s%+.1f", ok ? "" : "★", N[n].name, d); } printf("\n"); }
  return miss; }
