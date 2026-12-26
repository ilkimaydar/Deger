// Counting engine. A record is a box lo[j][i] <= hi[j][i] (float32, one array per attribute j). A query limits some attributes by a closed interval [p, q] and asks for
// the boxes that meet it. A layout is an order of the records that is cut into blocks; a query reads a block if the smallest box of the block meets the query.
// Plain C interface for ctypes. No global state: every call may run in its own thread. Only integers decide, so every machine gives the same layout.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <vector>
using std::vector; typedef int64_t i64; typedef int32_t i32; typedef uint32_t u32; typedef uint64_t u64; typedef uint16_t u16;
static const float INF = std::numeric_limits<float>::infinity();
extern "C" {
// ---- place on a Hilbert curve (transform of J. Skilling): d attributes of b bits each, d * b <= 64. x: d arrays of n values
void hilbert(i64 n, int d, int b, const u16* const* x, u64* key) {
  for (i64 i = 0; i < n; i++) {
    u32 X[16]; for (int j = 0; j < d; j++) X[j] = x[j][i] >> (16 - b);
    u32 M = 1u << (b - 1), P, Q, t;
    for (Q = M; Q > 1; Q >>= 1) { P = Q - 1; for (int j = 0; j < d; j++) if (X[j] & Q) X[0] ^= P; else { t = (X[0] ^ X[j]) & P; X[0] ^= t; X[j] ^= t; } }
    for (int j = 1; j < d; j++) X[j] ^= X[j - 1];
    t = 0; for (Q = M; Q > 1; Q >>= 1) if (X[d - 1] & Q) t ^= Q - 1;
    for (int j = 0; j < d; j++) X[j] ^= t;
    u64 k = 0; for (int q = b - 1; q >= 0; q--) for (int j = 0; j < d; j++) k = k << 1 | (X[j] >> q & 1);
    key[i] = k;
  }
}
// ---- number made of chosen bits: pat holds len attributes, most significant first; the t-th entry of an attribute takes its t-th highest bit
void weave(i64 n, const u16* const* x, int len, const i32* pat, u64* key) {
  std::fill(key, key + n, 0); int used[32] = {0};
  for (int t = 0; t < len; t++) { int j = pat[t], s = 15 - used[j]++; if (s < 0) continue; const u16* c = x[j]; for (i64 i = 0; i < n; i++) key[i] = key[i] << 1 | (c[i] >> s & 1); }
}
// ---- number of edges <= v for every value: edges sorted, m <= 65535
void bucket(i64 n, const float* v, i64 m, const float* edge, u16* out) {
  for (i64 i = 0; i < n; i++) { const float x = v[i]; const float* a = edge; i64 l = m; while (l > 0) { i64 h = l / 2; if (a[h] <= x) a += h + 1, l -= h + 1; else l = h; } out[i] = u16(a - edge); }
}
// ---- smallest boxes of m blocks. of: block of each record. out: m x d
void boxes(i64 n, int d, const float* lo, const float* hi, i64 m, const i32* of, float* blo, float* bhi) {
  vector<float> A(m), B(m);
  for (int j = 0; j < d; j++) { const float *L = lo + j * n, *H = hi + j * n; std::fill(A.begin(), A.end(), INF); std::fill(B.begin(), B.end(), -INF);
    for (i64 i = 0; i < n; i++) { i32 v = of[i]; if (L[i] < A[v]) A[v] = L[i]; if (H[i] > B[v]) B[v] = H[i]; }
    for (i64 v = 0; v < m; v++) blo[v * d + j] = A[v], bhi[v * d + j] = B[v]; }
}
// ---- cost of k queries on m blocks of size[v] records: blocks read, records in them, runs of neighboring blocks. p, q: k x d, infinite where nothing is limited
void cost(int d, i64 m, const i64* size, const float* blo, const float* bhi, i64 k, const float* p, const float* q, i32* blk, i64* rec, i32* run, uint8_t* hits) {
  vector<float> A(m * d), B(m * d); for (i64 v = 0; v < m; v++) for (int j = 0; j < d; j++) A[j * m + v] = blo[v * d + j], B[j * m + v] = bhi[v * d + j];
  vector<uint8_t> own(m);
  for (i64 t = 0; t < k; t++) {
    uint8_t* h = hits ? hits + t * m : own.data(); std::memset(h, 1, m);
    for (int j = 0; j < d; j++) { float x = p[t * d + j], y = q[t * d + j]; if (x == -INF && y == INF) continue; const float *a = &A[j * m], *b = &B[j * m]; for (i64 v = 0; v < m; v++) h[v] &= (uint8_t)((a[v] <= y) & (b[v] >= x)); }
    i64 r = 0; i32 c = 0, u = 0; uint8_t was = 0; for (i64 v = 0; v < m; v++) { if (h[v]) { r += size[v]; c++; u += !was; } was = h[v]; }
    blk[t] = c; rec[t] = r; run[t] = u;
  }
}
// ---- number of boxes that meet each query (plain count)
void answers(i64 n, int d, const float* lo, const float* hi, i64 k, const float* p, const float* q, i64* cnt) {
  const i64 S = 1 << 14; vector<uint8_t> hit(S);
  for (i64 t = 0; t < k; t++) { i64 c = 0;
    for (i64 s = 0; s < n; s += S) { i64 e = std::min(n, s + S), m = e - s; std::memset(hit.data(), 1, m); uint8_t* h = hit.data();
      for (int j = 0; j < d; j++) { float x = p[t * d + j], y = q[t * d + j]; if (x == -INF && y == INF) continue; const float *a = lo + j * n + s, *b = hi + j * n + s; for (i64 i = 0; i < m; i++) h[i] &= (uint8_t)((a[i] <= y) & (b[i] >= x)); }
      for (i64 i = 0; i < m; i++) c += h[i]; }
    cnt[t] = c; }
}
// ---- windows with a wanted number of records: for the center with ranks z (k x d) and the attributes of mask[t] the half width in ranks such that `want` records lie within it in all of them
void widths(i64 n, int d, const u32* rk, i64 k, const u32* zz, const u32* mask, const i64* want, u32* w) {
  const i64 S = 4096, few = 16; vector<u32> D(S), near; near.reserve(1 << 16);
  auto scan = [&](i64 t, u32 most, i64 every) {                    // distances of at most `most`, of every `every`-th piece of the table
    near.clear(); const u32* z = zz + t * d;
    for (i64 s = 0; s < n; s += S * every) { const i64 m = std::min(n - s, S); std::fill(D.begin(), D.begin() + m, 0u);
      for (int j = 0; j < d; j++) if (mask[t] >> j & 1) { const u32* r = rk + j * n + s; const u32 c = z[j]; u32* D_ = D.data(); for (i64 i = 0; i < m; i++) { u32 a = r[i] > c ? r[i] - c : c - r[i]; D_[i] = a > D_[i] ? a : D_[i]; } }
      i64 c = i64(near.size()); near.resize(c + m); u32* o = near.data() + c; i64 a = 0; for (i64 i = 0; i < m; i++) { o[a] = D[i]; a += D[i] <= most; } near.resize(c + a); } };
  for (i64 t = 0; t < k; t++) { const i64 q = std::min(std::max<i64>(want[t], 1), n); u32 most = ~0u;
    if (n > 64 * S) {                                              // a sixteenth of the table bounds the width, then the whole table is read once
      scan(t, ~0u, few); const i64 e = q / few, g = std::min<i64>(near.size(), e + 6 * i64(std::sqrt(double(e))) + 12) - 1; std::nth_element(near.begin(), near.begin() + g, near.end()); most = near[g]; }
    scan(t, most, 1); if (i64(near.size()) < q) scan(t, ~0u, 1);
    std::nth_element(near.begin(), near.begin() + q - 1, near.end()); w[t] = near[q - 1]; }
}
// ---- k-d tree with m leaves of equal size: cuts at the medians (in proportion to the leaves of both halves) of g attributes in turn. rk: g arrays of distinct ranks. of: leaf of each record
void kd(i64 n, int g, const u32* rk, i64 m, i32* of) {
  vector<i32> id(n); for (i64 i = 0; i < n; i++) id[i] = i32(i);
  struct Job { i64 s, e, b, first; int t; }; vector<Job> st{{0, n, m, 0, 0}};
  while (!st.empty()) { Job J = st.back(); st.pop_back(); if (J.b == 1) { for (i64 i = J.s; i < J.e; i++) of[id[i]] = i32(J.first); continue; }
    i64 l = J.b / 2, c = J.s + (J.e - J.s) * l / J.b; const u32* r = rk + (J.t % g) * n; std::nth_element(id.begin() + J.s, id.begin() + c, id.begin() + J.e, [r](i32 a, i32 b) { return r[a] < r[b]; });
    st.push_back({J.s, c, l, J.first, J.t + 1}); st.push_back({c, J.e, J.b - l, J.first + l, J.t + 1}); }
}
}
// ---- blocks cut at the ends of the sample queries from the top down (greedy form of the Qd-tree): a part is cut where the number of (record, query) pairs that have to be read falls most, and both
// halves keep at least `least` records. A part without a useful cut keeps the general order and is cut into blocks of about 4/3 `least` records, which is the mean size of the parts that were cut as
// far as possible, so that blocks are equally large whether queries cut there or not; every block holds from `least` up to below twice `least` records. For the cuts a record is known by two numbers per
// limited attribute: u = how many of the sorted lower limits are <= hi, v = how many of the sorted upper limits are < lo. So lower limit number i is met if i < u, upper limit number i if i >= v.
static i64 pieces(i64 m, i64 least) { return std::max<i64>(1, (6 * m + 4 * least) / (8 * least)); }      // blocks of a part of m records: m / (4/3 least), rounded
struct Greedy {
  i64 n, k; int g; const i32 *ip, *iq; const i64* w; vector<i32> np, nq; i64 least; vector<u16> U, V, tU, tV; vector<i32> id, tid;     // ip, iq: k x g numbers of the limits, -1 = no lower limit, nq = no upper limit
  vector<i64> leaf_s, leaf_e; i64 cuts, blind; vector<i64> cu, cv, WP, WQ; vector<i32> mv, mu;
  struct Cut { i64 save = 0; int j = -1; bool up = false; i32 at = 0; };
  Cut best(i64 s, i64 e, const vector<i32>& act) {
    Cut B; const i64 m = e - s; i64 all = 0; for (i32 t : act) all += w[t];
    for (int j = 0; j < g; j++) {
      const i32 P = np[j], Q = nq[j]; std::fill(WP.begin(), WP.begin() + P + 2, 0); std::fill(WQ.begin(), WQ.begin() + Q + 2, 0); i64 lim = 0;      // WP[i + 1]: weight of lower limit i, WP[0]: none; WQ[i]: weight of upper limit i, WQ[Q]: none
      for (i32 t : act) { i32 a = ip[i64(t) * g + j], b = iq[i64(t) * g + j]; if (a < 0 && b >= Q) continue; lim += w[t]; WP[a + 1] += w[t]; WQ[b] += w[t]; }
      if (!lim) continue;
      const i64 free = all - lim, now = m * all; const u16 *u = &U[j * n], *v = &V[j * n];
      std::fill(cu.begin(), cu.begin() + P + 1, 0); std::fill(cv.begin(), cv.begin() + Q + 1, 0); std::fill(mv.begin(), mv.begin() + P + 1, Q + 1); std::fill(mu.begin(), mu.begin() + Q + 1, -1);
      for (i64 i = s; i < e; i++) { const i32 a = u[i], b = v[i]; cu[a]++; cv[b]++; if (b < mv[a]) mv[a] = b; if (a > mu[b]) mu[b] = a; }
      vector<i64> SP(P + 2, 0), SQ(Q + 2, 0); for (i32 i = 0; i <= P; i++) SP[i + 1] = SP[i] + WP[i]; for (i32 i = Q; i >= 0; i--) SQ[i] = SQ[i + 1] + WQ[i];      // SP[x + 1]: lower limits number < x and none; SQ[x]: upper limits number >= x and none
      vector<i32> right(P + 2, Q + 1); for (i32 i = P; i >= 0; i--) right[i] = std::min(right[i + 1], mv[i]);
      i64 a = 0; i32 top = -1;                                     // cut below lower limit i: left = records with u <= i
      for (i32 i = 0; i < P; i++) { if (cu[i]) a += cu[i], top = i; if (!WP[i + 1] || a < least || m - a < least) continue;
        i64 save = now - (a * (free + SP[top + 1]) + (m - a) * (free + SQ[right[i + 1]])); if (save > B.save) B.save = save, B.j = j, B.up = true, B.at = i; }
      vector<i32> next(Q + 2, Q + 1); for (i32 i = Q; i >= 0; i--) next[i] = cv[i] ? i : next[i + 1];
      a = 0; top = -1;                                             // cut above upper limit i: left = records with v <= i
      for (i32 i = 0; i < Q; i++) { if (cv[i]) a += cv[i], top = std::max(top, mu[i]); if (!WQ[i] || a < least || m - a < least) continue;
        i64 save = now - (a * (free + SP[top + 1]) + (m - a) * (free + SQ[next[i + 1]])); if (save > B.save) B.save = save, B.j = j, B.up = false, B.at = i; } }
    return B;
  }
  void go(i64 s, i64 e, const vector<i32>& act) {
    if (e - s < 2 * least) { leaf_s.push_back(s); leaf_e.push_back(e); return; }
    Cut B; if (!act.empty()) B = best(s, e, act);
    if (B.j < 0) { blind += e - s; leaf_s.push_back(s); leaf_e.push_back(e); return; }
    cuts++; const u16* z = B.up ? &U[B.j * n] : &V[B.j * n]; vector<uint8_t> left(e - s); i64 a = 0; for (i64 i = s; i < e; i++) { left[i - s] = z[i] <= B.at; a += left[i - s]; }
    vector<i32> u1(g), v1(g), u2(g), v2(g); const uint8_t* L = left.data();
    for (int j = 0; j < g; j++) for (int side = 0; side < 2; side++) { u16 *X = side ? &V[j * n] : &U[j * n], *Y = side ? tV.data() : tU.data(); i64 x = s, y = 0; i32 a1 = side ? 1 << 30 : -1, a2 = a1;
      if (side) for (i64 i = s; i < e; i++) { u16 r = X[i]; if (L[i - s]) { X[x++] = r; if (r < a1) a1 = r; } else { Y[y++] = r; if (r < a2) a2 = r; } }
      else for (i64 i = s; i < e; i++) { u16 r = X[i]; if (L[i - s]) { X[x++] = r; if (r > a1) a1 = r; } else { Y[y++] = r; if (r > a2) a2 = r; } }
      std::copy(Y, Y + y, X + x); (side ? v1 : u1)[j] = a1; (side ? v2 : u2)[j] = a2; }
    { i64 x = s, y = 0; for (i64 i = s; i < e; i++) { i32 r = id[i]; if (L[i - s]) id[x++] = r; else tid[y++] = r; } std::copy(tid.begin(), tid.begin() + y, id.begin() + x); }
    vector<uint8_t>().swap(left); vector<i32> A, C; for (i32 t : act) { bool x = true, y = true; for (int j = 0; j < g; j++) { i32 a_ = ip[i64(t) * g + j], b_ = iq[i64(t) * g + j]; x = x && a_ < u1[j] && b_ >= v1[j]; y = y && a_ < u2[j] && b_ >= v2[j]; } if (x) A.push_back(t); if (y) C.push_back(t); }
    go(s, s + a, A); go(s + a, e, C);
  }
  i64 count() const { i64 b = 0; for (size_t i = 0; i < leaf_s.size(); i++) b += pieces(leaf_e[i] - leaf_s[i], least); return b; }
};
extern "C" {
// Greedy layout with `target` blocks within `tol`: `least` starts at first and is corrected until the number of blocks fits: by the ratio, then between the closest smaller and larger size
// (at most `tries` trees; the closest one is kept).
// lo, hi: d x n; cl, ch: numbers of the buckets of lo and hi, edge: d x ne sorted edges of the buckets; p, q: k x d; w: whole-number weights; order: general order of the records or null for the
// order in which they are stored. of: block of each record; size: records of each block (cap entries). info: least, trees built, cuts, records in parts without a useful cut, parts
i64 greedy(i64 n, int d, const float* lo, const float* hi, const u16* cl, const u16* ch, i64 ne, const float* edge, i64 k, const float* p, const float* q, const i64* w, i64 target, double tol, i64 first, int tries, const i32* order, i64 cap, i32* of, i64* size, i32* of2, i64* info) {
  vector<int> dims; for (int j = 0; j < d; j++) { bool any = false; for (i64 t = 0; t < k; t++) any = any || p[t * d + j] != -INF || q[t * d + j] != INF; if (any) dims.push_back(j); }
  const int g = int(dims.size()); Greedy T; T.n = n; T.k = k; T.g = g; T.w = w; vector<i32> ip(k * g + 1), iq(k * g + 1); T.np.resize(g); T.nq.resize(g); vector<u16> U0(size_t(g) * n), V0(size_t(g) * n); size_t most = 0;
  for (int a = 0; a < g; a++) { int j = dims[a]; vector<float> P, Q; for (i64 t = 0; t < k; t++) { if (p[t * d + j] != -INF) P.push_back(p[t * d + j]); if (q[t * d + j] != INF) Q.push_back(q[t * d + j]); }
    for (auto* z : {&P, &Q}) { std::sort(z->begin(), z->end()); z->erase(std::unique(z->begin(), z->end()), z->end()); } if (P.size() > 65000 || Q.size() > 65000) return -1;
    T.np[a] = i32(P.size()); T.nq[a] = i32(Q.size()); most = std::max({most, P.size(), Q.size()});
    for (i64 t = 0; t < k; t++) { float x = p[t * d + j], y = q[t * d + j]; ip[t * g + a] = x == -INF ? -1 : i32(std::lower_bound(P.begin(), P.end(), x) - P.begin()); iq[t * g + a] = y == INF ? i32(Q.size()) : i32(std::lower_bound(Q.begin(), Q.end(), y) - Q.begin()); }
    // a bucket c holds the values from edge[c - 1] up to below edge[c]; if no limit lies strictly inside, the number is the same for the whole bucket
    const float* E = edge + j * ne; vector<i32> LU(ne + 1), LV(ne + 1);
    for (i64 c = 0; c <= ne; c++) { float a0 = c ? E[c - 1] : -INF, a1 = c < ne ? E[c] : INF;
      i32 x0 = i32(std::upper_bound(P.begin(), P.end(), a0) - P.begin()), x1 = i32(std::lower_bound(P.begin(), P.end(), a1) - P.begin()); LU[c] = x1 <= x0 ? x0 : -1;                   // limits in (a0, a1) change the count
      i32 y0 = i32(std::lower_bound(Q.begin(), Q.end(), a0) - Q.begin()), y1 = i32(std::lower_bound(Q.begin(), Q.end(), a1) - Q.begin()); LV[c] = y1 <= y0 ? y0 : -1; }                   // limits in [a0, a1) change it
    const float *L = lo + j * n, *H = hi + j * n; const u16 *CL = cl + j * n, *CH = ch + j * n; u16 *u = &U0[size_t(a) * n], *v = &V0[size_t(a) * n];
    for (i64 i = 0; i < n; i++) { i32 x = LU[CH[i]], y = LV[CL[i]]; if (x < 0) x = i32(std::upper_bound(P.begin(), P.end(), H[i]) - P.begin()); if (y < 0) y = i32(std::lower_bound(Q.begin(), Q.end(), L[i]) - Q.begin()); u[i] = u16(x); v[i] = u16(y); } }
  T.ip = ip.data(); T.iq = iq.data(); T.tU.resize(n); T.tV.resize(n); T.tid.resize(n); T.cu.resize(most + 3); T.cv.resize(most + 3); T.WP.resize(most + 3); T.WQ.resize(most + 3); T.mv.resize(most + 3); T.mu.resize(most + 3);
  vector<i32> act(k); for (i64 t = 0; t < k; t++) act[t] = i32(t);
  i64 least = std::max<i64>(1, first), keep_least = 0, keep_off = -1, a0 = 0, m0 = 0, a1 = 0, m1 = 0; int built = 0; vector<i32> kid; vector<i64> ks, ke; i64 kc = 0, kb = 0;
  for (; built < tries;) { T.least = least; T.cuts = T.blind = 0; T.leaf_s.clear(); T.leaf_e.clear(); T.U = U0; T.V = V0; T.id.resize(n); for (i64 i = 0; i < n; i++) T.id[i] = i32(i); T.go(0, n, act); built++;
    i64 m = T.count(), off = m > target ? m - target : target - m; if (keep_off < 0 || off < keep_off) { keep_off = off; keep_least = least; kid.swap(T.id); ks = T.leaf_s; ke = T.leaf_e; kc = T.cuts; kb = T.blind; }
    if (double(off) <= tol * double(target)) break;
    if (m > target) a0 = least, m0 = m; else a1 = least, m1 = m;           // too many blocks: a larger least size, too few: a smaller one
    i64 nx = a0 && a1 ? a0 + (a1 - a0) * (m0 - target) / (m0 - m1) : (2 * least * m + target) / (2 * target);
    if (a0 && a1) nx = a1 - a0 < 2 ? 0 : std::min(std::max(nx, a0 + 1), a1 - 1); else if (nx == least) nx = m > target ? least + 1 : least - 1;
    if (nx < 1) break;
    least = nx; }
  // blocks: every part keeps the general order inside
  const i64 parts = i64(ks.size()); vector<i32> pof; vector<i64> bs; auto fill = [&](const vector<i32>& ids, i32* out) { i64 b0 = 0; for (i64 a = 0; a < parts; a++) { i64 s = ks[a], m = ke[a] - s, b = pieces(m, keep_least); for (i64 v = 0; v < b; v++) { i64 x = s + m * v / b, y = s + m * (v + 1) / b; for (i64 i = x; i < y; i++) out[ids[i]] = i32(b0 + v); if (bs.size() < size_t(b0 + v + 1)) bs.push_back(y - x); } b0 += b; } return b0; };
  i64 m = fill(kid, of); if (m > cap) return -2; std::copy(bs.begin(), bs.end(), size);
  if (order && of2) { vector<i32> part(n); for (i64 a = 0; a < parts; a++) for (i64 i = ks[a]; i < ke[a]; i++) part[kid[i]] = i32(a); vector<i64> at(ks); vector<i32> sorted(n); for (i64 i = 0; i < n; i++) { i32 r = order[i]; sorted[at[part[r]]++] = r; } fill(sorted, of2); }
  info[0] = keep_least; info[1] = built; info[2] = kc; info[3] = kb; info[4] = parts; return m;
}
}
