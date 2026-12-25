// メモリ周りの配線を探すプログラム。3層(表 / 内側 / 裏)の格子の上で、全部の線を引いては引き直し、重なりがなくなるまで続ける。
// 使い方: router 入力 出力 [繰り返し回数] [乱数の種]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#define NL 3
#define MAXN 400
static int NX, NY, NC; static double X0, Y0, G; // 格子
static inline int ID(int l, int y, int x) { return (l * NY + y) * NX + x; }
typedef struct { double x, y, w, h, rot; int l, own, grp; } Pad;              // own=電気的な網, l=-1 で全層
typedef struct { char name[40]; int kind, own, grp, layers, prio, src, dst; double cx[2], cy[2]; int cl; int dir0, dir1; } Net;
// kind: 0=1本の線 1=差動の組(中心線) 2=電源へのビア 3=直列抵抗を通る線
static Pad *P; static int nP; static Net N[MAXN]; static int nN; static int nS; static int SL[64], SR[64];
static int *ownT, *padT, *ownV, *ownP;           // 動かない障害物: 網番号(0=なし, -1=誰も通れない), padT=どのパッドの範囲か
static uint8_t *zone;                             // 1=BGA の中(細い線)
static uint16_t *oT, *oV, *oP, *oH; static float *hT, *hV; static int *mark; static int stampId = 1;
typedef struct { int *c; int n, cap; } Vec; static void push(Vec *v, int x) { if (v->n == v->cap) { v->cap = v->cap ? v->cap * 2 : 1024; v->c = realloc(v->c, 4 * v->cap); } v->c[v->n++] = x; }
static Vec sT[MAXN], sV[MAXN], sP[MAXN], sH[MAXN], path[MAXN]; static int slotUse[64]; static float slotH[64]; static int slotOf[MAXN]; static int padUse[4000]; static float padH[4000]; static int endPad[MAXN];
static double W_in = .10, W_out = .12, W_mid = .11, C_in = .10, C_out = .15, VIA = .40, CV = .10, HALO = .30, HD = .125;
static double wid(int l, int z) { return l == 1 ? W_mid : z ? W_in : W_out; }
static double clr(int z) { return z ? C_in : C_out; }
static double padDist(const Pad *q, double x, double y) { double a = q->rot * M_PI / 180, dx = x - q->x, dy = y - q->y, u = dx * cos(a) - dy * sin(a), v = dx * sin(a) + dy * cos(a);
  if (q->w == q->h && q->rot == 0) return hypot(dx, dy) - q->w / 2; double r = 0; /* 角の丸みは見込まない(安全側) */ u = fabs(u) - q->w / 2 + r; v = fabs(v) - q->h / 2 + r; return hypot(fmax(u, 0), fmax(v, 0)) + fmin(fmax(u, v), 0) - r; }
static void own1(int *m, int c, int o) { if (m[c] == 0) m[c] = o; else if (m[c] != o) m[c] = -1; }
static void staticMaps(void) {
  for (int i = 0; i < nP; i++) { Pad *q = P + i; double R = hypot(q->w, q->h) / 2 + 1.0; int x0 = (q->x - R - X0) / G, x1 = (q->x + R - X0) / G, y0 = (q->y - R - Y0) / G, y1 = (q->y + R - Y0) / G;
    for (int y = y0 < 0 ? 0 : y0; y <= y1 && y < NY; y++) for (int x = x0 < 0 ? 0 : x0; x <= x1 && x < NX; x++) { double d = padDist(q, X0 + x * G, Y0 + y * G) + 1e-6; int z = zone[y * NX + x];
      if (d < VIA / 2 + .10) own1(ownV, y * NX + x, -1); // パッドの上と際にはビアを置かない
      for (int l = 0; l < NL; l++) if (q->l < 0 || q->l == l) { int c = ID(l, y, x); double e = z ? .09 : .12; if (d < wid(l, z) / 2 + e) { own1(ownT, c, q->own); if (padT[c] == 0) padT[c] = i + 1; else if (padT[c] != i + 1 && P[padT[c]-1].own != q->own) padT[c] = -1; }
        if (d < HD + .05 + (z ? .10 : .15)) own1(ownP, c, q->own); } } }
}
// 引いた線の周りの「他の線が入れない範囲」を記録する
static void disk(Vec *v, uint16_t *o, int *mk, int base, int l, int cy, int cx, double r, int sid, int out) { int k = r / G + 1; double r2 = (r - 1e-6) * (r - 1e-6) / (G * G); for (int j = -k; j <= k; j++) { int y = cy + j; if (y < 0 || y >= NY) continue; for (int i = -k; i <= k; i++) { if (i * i + j * j >= r2) continue; int x = cx + i; if (x < 0 || x >= NX || (out && zone[y * NX + x])) continue; int c = l < 0 ? y * NX + x : ID(l, y, x); if (mk[c] == sid) continue; mk[c] = sid; o[c]++; push(v, c); } } }
static int *mT, *mV, *mP, *mH;
static void unstamp(int n) { for (int i = 0; i < sT[n].n; i++) oT[sT[n].c[i]]--; for (int i = 0; i < sV[n].n; i++) oV[sV[n].c[i]]--; for (int i = 0; i < sP[n].n; i++) oP[sP[n].c[i]]--; for (int i = 0; i < sH[n].n; i++) oH[sH[n].c[i]]--; sT[n].n = sV[n].n = sP[n].n = sH[n].n = 0; if (slotOf[n] >= 0) { slotUse[slotOf[n]]--; slotOf[n] = -1; } if (endPad[n] >= 0) { padUse[endPad[n]]--; endPad[n] = -1; } }
static double HL[MAXN]; // 長さを足す場所として、線ごとに広げておく余白(mm)
static void stamp(int n) { int sid = ++stampId; double e = N[n].kind == 1 ? HD : 0; int prev = -1;
  for (int i = 0; i < path[n].n; i++) { int c = path[n].c[i]; if (c < 0) { prev = -1; continue; } int l = c / (NX * NY), r = c % (NX * NY), y = r / NX, x = r % NX, z = zone[r]; double w = e > 0 ? .10 : wid(l, z), wo = wid(l, 0), wi = wid(l, 1);
    // 必要な間隔: どちらも BGA の外なら C_out、そうでなければ C_in
    disk(&sT[n], oT, mT, 0, l, y, x, e + w / 2 + C_in + (z ? wo : wi) / 2, sid, 0); disk(&sP[n], oP, mP, 0, l, y, x, e + w / 2 + C_in + HD + .05, sid, 0); if (!z) { disk(&sT[n], oT, mT, 0, l, y, x, e + w / 2 + C_out + wo / 2, sid, 1); disk(&sP[n], oP, mP, 0, l, y, x, e + w / 2 + C_out + HD + .05, sid, 1); }
    disk(&sV[n], oV, mV, 0, -1, y, x, e + w / 2 + CV + VIA / 2, sid, 0); if (!z) disk(&sH[n], oH, mH, 0, l, y, x, e + w + HALO + HL[n], sid, 0);
    if (prev >= 0 && prev / (NX * NY) != l) { for (int m = 0; m < NL; m++) { disk(&sT[n], oT, mT, 0, m, y, x, VIA / 2 + CV + wid(m, z) / 2, sid, 0); if (z) disk(&sT[n], oT, mT, 0, m, y, x, VIA / 2 + CV + wid(m, 0) / 2, sid, 1); disk(&sP[n], oP, mP, 0, m, y, x, VIA / 2 + CV + HD + .05, sid, 0); } disk(&sV[n], oV, mV, 0, -1, y, x, VIA + CV, sid, 0); }
    prev = c; } }
// 優先度つき待ち行列
typedef struct { float f; int s; } HE; static HE *hp; static int hn, hcap; static void hpush(float f, int s) { if (hn == hcap) { hcap = hcap ? hcap * 2 : 1 << 20; hp = realloc(hp, hcap * sizeof(HE)); } int i = hn++; while (i) { int p = (i - 1) / 2; if (hp[p].f <= f) break; hp[i] = hp[p]; i = p; } hp[i].f = f; hp[i].s = s; }
static HE hpop(void) { HE r = hp[0], e = hp[--hn]; int i = 0; for (;;) { int c = 2 * i + 1; if (c >= hn) break; if (c + 1 < hn && hp[c+1].f < hp[c].f) c++; if (hp[c].f >= e.f) break; hp[i] = hp[c]; i = c; } hp[i] = e; return r; }
static float *gc; static int *from; static int *gen; static int curGen; static int8_t *dirOf;
static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1}, DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};
static double crit[MAXN], critK = 0; static double pf = .5, viaC = 1.2, haloC = .35; static float lenCost[3] = {1, 1, 1};
static double winM = 0, hW = 1, gCap = 1e9; // 仕上げのとき: 探す範囲の余白(mm)、目標へ向かう強さ、費用の上限
static int cellOf(double x, double y) { return (int)lround((y - Y0) / G) * NX + (int)lround((x - X0) / G); }
// 差動の組。向きも状態に入れて、急な折れ(45度を超える)を禁じる
static double wl[4], wlC = 0; // クロックを外回りにして長さをかせぐための「通りにくい範囲」
static int routePair(int n) { int wal = wlC > 0 && N[n].cl == 2; Net *q = &N[n]; int A = NX * NY, own = q->own, base = ID(q->cl, 0, 0); curGen++; hn = 0; double tx = q->cx[1], ty = q->cy[1]; int s0 = cellOf(q->cx[0], q->cy[0]) + A * q->dir0, t0 = cellOf(tx, ty) + A * q->dir1, goal = -1; gen[s0] = curGen; gc[s0] = 0; from[s0] = -1; hpush(0, s0);
  while (hn) { HE e = hpop(); int s = e.s, r = s % A, d0 = s / A, y = r / NX, x = r % NX; float g0 = gc[s]; double dx = fabs(X0 + x * G - tx), dy = fabs(Y0 + y * G - ty), h = dx > dy ? dx + .4142 * dy : dy + .4142 * dx; if (e.f > g0 + h + 1e-3) continue; if (s == t0) { goal = s; break; }
    for (int u = -1; u <= 1; u++) { int d = (d0 + u + 8) % 8, nx = x + DX[d], ny = y + DY[d]; if (nx < 1 || ny < 1 || nx >= NX - 1 || ny >= NY - 1) continue; int rr = ny * NX + nx, k = base + rr; if (ownP[k] && ownP[k] != own) continue; { double ax = X0 + nx * G - tx, ay = Y0 + ny * G - ty, bx = X0 + nx * G - q->cx[0], by = Y0 + ny * G - q->cy[0]; int e = q->dir1, b = q->dir0; if ((ax * DX[e] + ay * DY[e] > .02 && hypot(ax, ay) < 2.1) || (bx * DX[b] + by * DY[b] < -.02 && hypot(bx, by) < 1.4)) continue; } /* 自分の引き出し部分の上を通らない */ double st = (d & 1) ? 1.41421356 * G : G; double wx = X0 + nx * G, wy = Y0 + ny * G; float ng = g0 + st * (1 + hT[k]) * (1 + pf * oP[k]) + (wal && wx > wl[0] && wx < wl[2] && wy > wl[1] && wy < wl[3] ? st * wlC : 0) + (u ? .3 : 0) + (zone[rr] ? 0 : st * haloC * oH[k]); int ns = rr + A * d; if (gen[ns] != curGen || ng < gc[ns] - 1e-6) { gen[ns] = curGen; gc[ns] = ng; from[ns] = s; dx = fabs(X0 + nx * G - tx); dy = fabs(Y0 + ny * G - ty); hpush(ng + (dx > dy ? dx + .4142 * dy : dy + .4142 * dx), ns); } } }
  path[n].n = 0; if (goal < 0) return 0; Vec t = {0}; for (int s = goal; s >= 0; s = from[s]) push(&t, base + s % A); for (int i = t.n - 1; i >= 0; i--) push(&path[n], t.c[i]); free(t.c); return 1; }
static int route(int n) { Net *q = &N[n]; if (q->kind == 1) return routePair(n); double ck = 1 - crit[n], hk = haloC * (1 - .85 * crit[n]); int tt = q->src >= 0 ? cellOf(P[q->src].x, P[q->src].y) : 0; (void)tt; int S = NX * NY * NL, ph2 = q->kind == 3; curGen++; hn = 0; double tx = 0, ty = 0; int T = 0; int own = q->own;
  int tcell = -1; if (q->kind == 1) { tcell = ID(q->cl, 0, 0) + cellOf(q->cx[1], q->cy[1]); tx = q->cx[1]; ty = q->cy[1]; } else if (q->dst >= 0) { tx = P[q->dst].x; ty = P[q->dst].y; }
  int wx0 = 1, wy0 = 1, wx1 = NX - 1, wy1 = NY - 1; if (winM > 0 && q->src >= 0) { double a = P[q->src].x, b = a, c = P[q->src].y, d = c; if (q->dst >= 0) { double u = P[q->dst].x, v = P[q->dst].y; if (u < a) a = u; if (u > b) b = u; if (v < c) c = v; if (v > d) d = v; } else if (q->grp > 0) for (int i = 0; i < nP; i++) if (P[i].grp == q->grp) { if (P[i].x < a) a = P[i].x; if (P[i].x > b) b = P[i].x; if (P[i].y < c) c = P[i].y; if (P[i].y > d) d = P[i].y; } double m = q->kind == 2 ? 1.6 : winM; wx0 = fmax(1, (a - m - X0) / G); wx1 = fmin(NX - 1, (b + m - X0) / G); wy0 = fmax(1, (c - m - Y0) / G); wy1 = fmin(NY - 1, (d + m - Y0) / G); }
  int s0; if (q->kind == 1) s0 = ID(q->cl, 0, 0) + cellOf(q->cx[0], q->cy[0]); else s0 = ID(P[q->src].l, 0, 0) + cellOf(P[q->src].x, P[q->src].y);
  double sx = 0; for (int i = 0; i < nS; i++) sx += P[SL[i]].x / (nS ? nS : 1);
#define HEU(c, ph) (q->kind == 2 || (q->dst < 0 && q->kind == 0) ? 0 : heur(c, tx, ty))
  gen[s0] = curGen; gc[s0] = 0; from[s0] = -1; dirOf[s0] = q->kind == 1 ? q->dir0 : -1; hpush(0, s0); int goal = -1;
  while (hn) { HE e = hpop(); int s = e.s; int ph = s >= S, c = ph ? s - S : s, l = c / (NX * NY), r = c % (NX * NY), y = r / NX, x = r % NX; float g0 = gc[s];
    { double dx = fabs(X0 + x * G - tx), dy = fabs(Y0 + y * G - ty); double h = q->kind == 2 || (q->dst < 0 && q->kind != 1) ? 0 : hW * (dx > dy ? dx + .4142 * dy : dy + .4142 * dx); if (e.f > g0 + h + 1e-3) continue; if (g0 > gCap) break; }
    // 終わりの判定
    if (q->kind == 1) { if (c == tcell && (dirOf[s] == q->dir1 || (dirOf[s] + 1) % 8 == q->dir1 || (dirOf[s] + 7) % 8 == q->dir1)) { goal = s; break; } }
    else if (q->kind == 2) { if (q->grp >= 0 && from[s] >= 0 && (from[s] % S) / (NX * NY) != l) { goal = s; break; } int p = padT[c]; if (p > 0 && P[p-1].l < 0 && (q->grp >= 0 || q->dst < 0 || p - 1 == q->dst) && P[p-1].own == own && c == ID(l, 0, 0) + cellOf(P[p-1].x, P[p-1].y)) { goal = s; break; } } // 新しいビアを打つか、同じ網のビアに着く
    else { int p = padT[c]; if (p > 0 && P[p-1].l == l && (q->kind != 3 || ph) && c == ID(l, 0, 0) + cellOf(P[p-1].x, P[p-1].y) && (q->dst >= 0 ? p - 1 == q->dst : (P[p-1].grp == q->grp && q->grp > 0 && p - 1 != q->src))) { goal = s; break; } }
    int curPad = padT[c] > 0 && ownT[c] != own ? padT[c] : 0;
    for (int d = 0; d < 8; d++) { int nx = x + DX[d], ny = y + DY[d]; if (nx < wx0 || ny < wy0 || nx >= wx1 || ny >= wy1) continue; int pd = dirOf[s]; if (pd >= 0) { int t = abs(pd - d); if (t > 4) t = 8 - t; if (t > (q->kind == 1 ? 1 : 2)) continue; }
      int k = ID(l, ny, nx), rr = ny * NX + nx, z = zone[rr]; float occ, hist = hT[k];
      if (q->kind == 1) { if (ownP[k] && ownP[k] != own) continue; occ = oP[k]; }
      else { int o = ownT[k]; if (o && o != own) { int p = padT[k]; if (p <= 0 || o < 0) continue; // 他のパッドの範囲。入れるのは行き先の候補だけ
            int ok = 0; if (q->grp > 0 && P[p-1].grp == q->grp && q->kind == 0) ok = 1; if (q->kind == 3) for (int i = 0; i < nS; i++) if (p - 1 == (ph ? SR[i] : SL[i]) && (!ph || curPad == p)) ok = 1; /* 出るときは自分の抵抗の端子の上だけ */ if (q->kind == 3 && ph && q->dst == p - 1) ok = 1; if (!ok) continue; if (curPad && curPad != p) continue; }
        else if (curPad && !(q->kind == 3 && ph)) continue; else if (curPad) { int right = 0; for (int i = 0; i < nS; i++) if (curPad - 1 == SR[i]) right = 1; if (!right) continue; }
        occ = oT[k]; if (padT[k] > 0 && (padT[k] - 1 == q->src || padT[k] - 1 == q->dst)) occ = 0; }
      double st = (d & 1) ? 1.41421356 * G : G; int turn = pd >= 0 && pd != d; double lc = lenCost[l]; if (!(q->layers >> l & 1)) { if (!z) continue; lc = 3; }
      double cst = st * lc * (1 + hist * ck) * (1 + pf * occ * ck) + (turn ? .03 : 0) + (z ? 0 : st * hk * (oH[k] > 2 ? 2 : oH[k])); int ns = ph * S + k; float ng = g0 + cst; if (gen[ns] != curGen || ng < gc[ns] - 1e-6) { gen[ns] = curGen; gc[ns] = ng; from[ns] = s; dirOf[ns] = d; double dx = fabs(X0 + nx * G - tx), dy = fabs(Y0 + ny * G - ty); double h = q->kind == 2 || (q->dst < 0 && q->kind != 1) ? 0 : hW * (dx > dy ? dx + .4142 * dy : dy + .4142 * dx); hpush(ng + h, ns); } }
    if (q->kind == 1) continue;
    // ビア
    if (ownV[r] == 0 && !curPad) { // 組番号が負なら、今あるビアに着くまで引く
      int just = from[s] >= 0 && (from[s] % S) / (NX * NY) != l; if (!just) { double cst = (q->kind == 2 ? .3 : viaC) * (1 + hV[r] * ck) * (1 + pf * oV[r] * ck); for (int m = 0; m < NL; m++) if (m != l) { if (q->kind == 2 && q->grp >= 0 && m != 1) continue; if (!(q->layers >> m & 1) && q->kind != 2 && !zone[r]) continue; int k = ID(m, 0, 0) + r; if (ownT[k] && ownT[k] != own) continue; float oc = 0; for (int u = 0; u < NL; u++) { int kk = ID(u, 0, 0) + r; if (ownT[kk] && ownT[kk] != own && 0) oc += 1; } int ns = ph * S + k; float ng = g0 + cst + oc; if (gen[ns] != curGen || ng < gc[ns] - 1e-6) { gen[ns] = curGen; gc[ns] = ng; from[ns] = s; dirOf[ns] = -1; double dx = fabs(X0 + x * G - tx), dy = fabs(Y0 + y * G - ty); double h = q->kind == 2 || q->dst < 0 ? 0 : hW * (dx > dy ? dx + .4142 * dy : dy + .4142 * dx); hpush(ng + h, ns); } } } }
    // 直列抵抗を通る
    if (q->kind == 3 && !ph) { int p = padT[c]; if (p > 0) for (int i = 0; i < nS; i++) if (SL[i] == p - 1 && c == ID(l, 0, 0) + cellOf(P[p-1].x, P[p-1].y)) { int k = ID(P[SR[i]].l, 0, 0) + cellOf(P[SR[i]].x, P[SR[i]].y), ns = S + k; float ng = g0 + 1.0 + (.5 + slotH[i]) * (1 + 6 * pf * slotUse[i]); if (gen[ns] != curGen || ng < gc[ns] - 1e-6) { gen[ns] = curGen; gc[ns] = ng; from[ns] = s; dirOf[ns] = -1; double dx = fabs(P[SR[i]].x - tx), dy = fabs(P[SR[i]].y - ty); hpush(ng + hW * (dx > dy ? dx + .4142 * dy : dy + .4142 * dx), ns); } } }
  }
  path[n].n = 0; if (goal < 0) return 0; int s = goal, lastPh = goal >= S; Vec t = {0}; while (s >= 0) { int ph = s >= S; if (ph != lastPh) { push(&t, -1); lastPh = ph; } push(&t, s % S); s = from[s]; }
  for (int i = t.n - 1; i >= 0; i--) push(&path[n], t.c[i]); free(t.c);
  if (q->kind == 3) { for (int i = 1; i < path[n].n - 1; i++) if (path[n].c[i] == -1) { int p = padT[path[n].c[i-1]] - 1; for (int j = 0; j < nS; j++) if (SL[j] == p) { slotOf[n] = j; slotUse[j]++; } } }
  else if (q->kind == 0) { endPad[n] = padT[path[n].c[path[n].n-1]] - 1; padUse[endPad[n]]++; }
  return 1; }
static int *mS, sS_; // 直列抵抗の手前と先は別の網なので、自分どうしの重なりも調べる
static int selfHit(int n, int add) { if (N[n].kind == 1) { int A = NX * NY, k = 0; for (int i = 0; i < path[n].n; i += 4) for (int j = i + 40; j < path[n].n; j += 4) { int a = path[n].c[i] % A, b = path[n].c[j] % A; double dx = (a % NX - b % NX) * G, dy = (a / NX - b / NX) * G; if (dx * dx + dy * dy < .55 * .55) k++; } return k; } if (N[n].kind != 3) return 0; if (!mS) mS = calloc(NC, sizeof(int)); int A = NX * NY, k = 0, i = 0, prev = -1; sS_++;
  for (; i < path[n].n && path[n].c[i] >= 0; i++) { int c = path[n].c[i], l = c / A, r = c % A, x = r % NX, y = r / NX, v = prev >= 0 && prev / A != l; double R = (v ? VIA / 2 + CV + .06 : zone[r] ? .20 : .27) - 1e-6; int q = R / G + 1; for (int m = v ? 0 : l; m <= (v ? NL - 1 : l); m++) for (int j = -q; j <= q; j++) for (int u = -q; u <= q; u++) if ((j * j + u * u) * G * G < R * R && x + u >= 0 && x + u < NX && y + j >= 0 && y + j < NY) mS[ID(m, y + j, x + u)] = sS_; prev = c; }
  prev = -1; for (i++; i < path[n].n; i++) { int c = path[n].c[i]; if (mS[c] == sS_) { k++; if (add) hT[c] += .5; } if (prev >= 0 && prev / A != c / A) { int r = c % A, x = r % NX, y = r / NX; for (int j = -5; j <= 5; j++) for (int u = -5; u <= 5; u++) if (j * j + u * u < 26 && x + u >= 0 && x + u < NX && y + j >= 0 && y + j < NY) for (int m = 0; m < NL; m++) if (mS[ID(m, y + j, x + u)] == sS_ && 4 * (j * j + u * u) < 26) k++; } prev = c; } return k; }
// 動かない部品の端子に触れていないか(前の結果を読み込んだときのため)
static int fixedHit(int n) { int k = 0; Net *q = &N[n]; for (int i = 0; i < path[n].n; i++) { int c = path[n].c[i]; if (c < 0) continue; int o = q->kind == 1 ? ownP[c] : ownT[c]; if (!o || o == q->own) continue; int p = padT[c] - 1; if (q->kind != 1 && p >= 0 && (p == q->src || p == q->dst || p == endPad[n] || (slotOf[n] >= 0 && (p == SL[slotOf[n]] || p == SR[slotOf[n]])))) continue; k++; } return k; }
static int conflicts(int n, int add) { int k = selfHit(n, add) + fixedHit(n); int prev = -1; for (int i = 0; i < path[n].n; i++) { int c = path[n].c[i]; if (c < 0) { prev = -1; continue; } int r = c % (NX * NY); int o = (N[n].kind == 1 ? oP[c] : oT[c]) - 1; if (N[n].kind != 1 && padT[c] > 0 && (padT[c] - 1 == N[n].src || padT[c] - 1 == N[n].dst)) o = 0; if (o > 0) { k++; if (add) hT[c] += .35 * (o > 3 ? 3 : o); } if (prev >= 0 && prev / (NX * NY) != c / (NX * NY)) { o = oV[r] - 1; if (o > 0) { k++; if (add) hV[r] += .5; } } prev = c; }
  if (slotOf[n] >= 0 && slotUse[slotOf[n]] > 1) { k += 5; if (add) slotH[slotOf[n]] += .4; } if (N[n].kind == 0 && N[n].dst < 0 && endPad[n] >= 0 && padUse[endPad[n]] > 1) { k += 5; } return k; }
#include "tune.h"
static void save(const char *fn) { int A = NX * NY; FILE *f;f = fopen(fn, "w"); for (int n = 0; n < nN; n++) { fprintf(f, "NET %s %d %d %d %d\n", N[n].name, N[n].kind, slotOf[n], endPad[n], path[n].n ? conflicts(n, 0) : -1); for (int i = 0; i < path[n].n; i++) { int c = path[n].c[i]; if (c < 0) { fprintf(f, "J\n"); continue; } int r = c % A; fprintf(f, "%d %.3f %.3f\n", c / A, X0 + r % NX * G, Y0 + r / NX * G); } } fclose(f); }
static double gT[8], noise = 0;
#include <time.h>
#include "lns.h"
#include "cycle.h"
int main(int ac, char **av) { FILE *f = fopen(av[1], "r"); int iters = ac > 3 ? atoi(av[3]) : 40; srand(ac > 4 ? atoi(av[4]) : 1); char k[16]; P = malloc(sizeof(Pad) * 6000); double zb[32][4]; int nz = 0;
  while (fscanf(f, "%15s", k) == 1) { if (!strcmp(k, "GRID")) { double x1, y1; fscanf(f, "%lf %lf %lf %lf %lf", &X0, &Y0, &x1, &y1, &G); NX = (x1 - X0) / G + 1.5; NY = (y1 - Y0) / G + 1.5; NC = NX * NY * NL; }
    else if (!strcmp(k, "ZONE")) { fscanf(f, "%lf %lf %lf %lf", zb[nz], zb[nz] + 1, zb[nz] + 2, zb[nz] + 3); nz++; }
    else if (!strcmp(k, "PAD")) { Pad *q = P + nP++; fscanf(f, "%lf %lf %lf %lf %lf %d %d %d", &q->x, &q->y, &q->w, &q->h, &q->rot, &q->l, &q->own, &q->grp); }
    else if (!strcmp(k, "SLOT")) { fscanf(f, "%d %d", SL + nS, SR + nS); nS++; }
    else if (!strcmp(k, "NET")) { Net *q = N + nN++; fscanf(f, "%39s %d %d %d %d %d %d %d", q->name, &q->kind, &q->own, &q->grp, &q->layers, &q->prio, &q->src, &q->dst); if (q->kind == 1) fscanf(f, "%lf %lf %d %lf %lf %d %d", q->cx, q->cy, &q->dir0, q->cx + 1, q->cy + 1, &q->dir1, &q->cl); }
    else if (!strcmp(k, "FAN")) { char nm[40]; double v; if (fscanf(f, "%39s %lf", nm, &v) != 2) break; for (int i = 0; i < nN; i++) if (!strcmp(N[i].name, nm)) fanD[i] = v; }
    else if (!strcmp(k, "TG")) { int g; char nm[40]; TM m; if (fscanf(f, "%d %39s %lf %lf %lf", &g, nm, &m.lo, &m.hi, &m.ex) != 5) break; m.n = -1; for (int i = 0; i < nN; i++) if (!strcmp(N[i].name, nm)) m.n = i; if (m.n >= 0) tg[g][tn[g]++] = m; }
    else if (!strcmp(k, "PARAM")) { char a[16]; double v; fscanf(f, "%15s %lf", a, &v); if (!strcmp(a, "via")) viaC = v; else if (!strcmp(a, "halo")) haloC = v; else if (!strcmp(a, "cout")) C_out = v; else if (!strcmp(a, "crit")) critK = v; else if (!strcmp(a, "wx0")) wl[0] = v; else if (!strcmp(a, "wy0")) wl[1] = v; else if (!strcmp(a, "wx1")) wl[2] = v; else if (!strcmp(a, "wy1")) wl[3] = v; else if (!strcmp(a, "wall")) wlC = v; else if (!strcmp(a, "noise")) noise = v; else if (!strcmp(a, "lc0")) lenCost[0] = v; else if (!strcmp(a, "lc1")) lenCost[1] = v; else if (!strcmp(a, "lc2")) lenCost[2] = v; } }
  fclose(f); int A = NX * NY;
#define NEW(t, n) calloc(n, sizeof(t))
  ownT = NEW(int, NC); padT = NEW(int, NC); ownP = NEW(int, NC); ownV = NEW(int, A); zone = NEW(uint8_t, A); oT = NEW(uint16_t, NC); oP = NEW(uint16_t, NC); oH = NEW(uint16_t, NC); oV = NEW(uint16_t, A); hT = NEW(float, NC); hV = NEW(float, A); mT = NEW(int, NC); mP = NEW(int, NC); mH = NEW(int, NC); mV = NEW(int, A); gc = NEW(float, 8 * A); from = NEW(int, 8 * A); gen = NEW(int, 8 * A); dirOf = NEW(int8_t, 8 * A);
  for (int y = 0; y < NY; y++) for (int x = 0; x < NX; x++) for (int i = 0; i < nz; i++) if (X0 + x * G >= zb[i][0] && X0 + x * G <= zb[i][2] && Y0 + y * G >= zb[i][1] && Y0 + y * G <= zb[i][3]) zone[y * NX + x] = 1;
  staticMaps(); for (int i = 0; i < nN; i++) slotOf[i] = endPad[i] = -1; if (noise > 0) for (int i = 0; i < NC; i += 1) hT[i] = noise * (rand() / (double)RAND_MAX);
  int ord[MAXN]; for (int i = 0; i < nN; i++) ord[i] = i; for (int i = 1; i < nN; i++) for (int j = i; j && N[ord[j]].prio < N[ord[j-1]].prio; j--) { int t = ord[j]; ord[j] = ord[j-1]; ord[j-1] = t; }
  if (ac > 5 && av[5][0] != '-') { FILE *h = fopen(av[5], "r"); char ln[200]; int n = -1; // 前の結果から始める
    while (fgets(ln, 200, h)) { if (!strncmp(ln, "NET", 3)) { char nm[40]; int kd, so, ep, cf; sscanf(ln, "NET %39s %d %d %d %d", nm, &kd, &so, &ep, &cf); for (n = nN - 1; n >= 0 && strcmp(N[n].name, nm); n--); if (n >= 0) { slotOf[n] = so; endPad[n] = ep; if (so >= 0) slotUse[so]++; if (ep >= 0) padUse[ep]++; } } else if (n >= 0) { if (ln[0] == 'J') push(&path[n], -1); else { int l; double x, y; sscanf(ln, "%d %lf %lf", &l, &x, &y); push(&path[n], ID(l, 0, 0) + cellOf(x, y)); } } }
    fclose(h); for (int i = 0; i < nN; i++) if (path[i].n) stamp(i); }
  if (ac > 6 && atof(av[6]) < 0) { winM = 4.5; hW = 1.35; cycLim = -atof(av[6]); clock_gettime(CLOCK_MONOTONIC, &cy0); }
  if (ac > 6 && atof(av[6]) > 0) { lns(atof(av[6]), av[2]); return 0; }
  int prevOnly = ac > 5 && av[5][0] != '-' && !(ac > 6 && atof(av[6]) < 0); int clean = ac > 5 && av[5][0] != '-', pfit = 0; double bestSc = 1e9; static char force[MAXN]; int lastClean = 0; int best = 1 << 30; for (int it = 0; it < iters; it++) { int fail = 0; pf = .4 * pow(1.28, pfit++); if (pf > 60 || prevOnly) pf = 60;
    for (int a = 0; a < nN; a++) { int n = ord[a]; if ((clean || (it > 0 && it % 6) || prevOnly) && path[n].n && !force[n] && !conflicts(n, 0)) continue; force[n] = 0; unstamp(n); if (!route(n)) { fail++; if (it == iters - 1 || it == 0) printf("  道なし %s\n", N[n].name); continue; } stamp(n); }
    for (int g = 0; g < 8; g++) if (tn[g] && critK > 0) { double T = 1; for (int i = 0; i < tn[g]; i++) { double d = path[tg[g][i].n].n ? delayOf(tg[g][i].n) : 0; if (d > T) T = d; } for (int i = 0; i < tn[g]; i++) { int n = tg[g][i].n; double c = N[n].kind == 1 ? 0 : critK * pow(delayOf(n) / T, 6); crit[n] = .5 * crit[n] + .5 * c; } gT[g] = T; }
    int tot = 0, bad = 0; for (int n = 0; n < nN; n++) if (path[n].n) { int c = conflicts(n, 1); tot += c; bad += c > 0; } if (it % 5 == 4 || tot + fail == 0 || it == iters - 1) printf("回 %d 道なし %d 重なる線 %d (%d点) 最長 %.0f %.0f %.0f ps\n", it + 1, fail, bad, tot, gT[0], gT[1], gT[2]); fflush(stdout); if (tot + fail == 0) { if (ac > 6 && atof(av[6]) < 0) { if (cycle(av[2], force, it)) break; clean++; pfit = 5 + rand() % 8; lastClean = it; continue; } if (critK <= 0) break; double sc = gT[0] + gT[1] + gT[2]; if (sc < bestSc) { bestSc = sc; save(av[2]); printf("★保存 %d回目 最長 %.0f %.0f %.0f ps\n", it + 1, gT[0], gT[1], gT[2]); fflush(stdout); }
      // 重なりが消えたら、いちばん長い線とその周りを引き直してもっと短くする
      clean++; pfit = 5; for (int i = 0; i < NC; i++) hT[i] *= .35; for (int i = 0; i < A; i++) hV[i] *= .35; for (int i = 0; i < nS; i++) slotH[i] *= .35; for (int g = 0; g < 8; g++) for (int i = 0; i < tn[g]; i++) { int n = tg[g][i].n; if (delayOf(n) > .93 * gT[g] || rand() % 6 == 0) force[n] = 1; } } if (cyc && it - lastClean > 25) { nBack++; recall(force); pfit = 5 + rand() % 8; lastClean = it; } if (tot + 1000 * fail < best) best = tot + 1000 * fail; }
  if (ac > 6 && atof(av[6]) == 0) printf("長さが合わない線 %d\n", tune()); printf("残り:"); for (int n = 0; n < nN; n++) if (!path[n].n || conflicts(n, 0)) printf(" %s", N[n].name); printf("\n");
  if (bestSc > 1e8 && !cyc) save(av[2]); return 0; }
