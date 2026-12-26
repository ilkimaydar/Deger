// second.cpp: the greedy cuts once more, written independently of engine.cpp (sorted orders of the records and real numbers instead of counts per limit and whole numbers).
// Only used to count the main results a second time.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <numeric>
#include <vector>
using std::vector; typedef int64_t i64; typedef int32_t i32;
static const float INF = std::numeric_limits<float>::infinity();
// ---- blocks cut at the ends of queries, greedy from the top (after the greedy form of the Qd-tree): a part is cut where the number of (record, query) pairs that have to be read falls most;
// both halves keep at least `least` records. A part without a useful cut keeps the general order and is cut into blocks of about 4/3 `least` records.
struct Key { int j; bool up; };                                    // order by hi (cut below a lower limit p) or by lo (cut above an upper limit q)
struct Tree {
  const double* w = nullptr; i64 n; int d; const float *lo, *hi; i64 k; const float *p, *q; i64 least; const i32* gen; vector<Key> keys; vector<vector<i32>> ord; vector<uint8_t> left; vector<i32> tmp; vector<float> suf;
  vector<i64> start; vector<i32> perm; i64 cuts = 0, blind = 0; double gain = 0; int maxcuts; vector<i64> leafsize;
  void leaf(i64 s, i64 e) {                                        // ord.back() is the general order
    const vector<i32>& g = ord.back(); i64 m = e - s, b = std::max<i64>(1, i64(std::floor(double(m) / (4.0 * double(least) / 3.0) + 0.5))); leafsize.push_back(m);
    for (i64 v = 0; v < b; v++) { start.push_back(perm.size()); for (i64 i = s + m * v / b; i < s + m * (v + 1) / b; i++) perm.push_back(g[i]); }
  }
  struct Best { double save = 0; int key = -1; i64 at = 0; };
  struct VW { float v; double w; bool operator<(const VW& o) const { return v < o.v; } };
  static void sums(vector<VW>& A, vector<double>& S) { std::sort(A.begin(), A.end()); S.assign(A.size() + 1, 0); for (size_t i = 0; i < A.size(); i++) S[i + 1] = S[i] + A[i].w; }
  Best best(i64 s, i64 e, const vector<i32>& act) {
    Best B; i64 m = e - s; vector<VW> P, Q; vector<double> SP, SQ; double all = 0; for (i32 t : act) all += w[t];
    for (size_t h = 0; h < keys.size(); h++) { int j = keys[h].j; bool up = keys[h].up; const float *L = lo + j * n, *H = hi + j * n; const i32* o = ord[h].data() + s; P.clear(); Q.clear(); double u = 0;
      for (i32 t : act) { float x = p[t * d + j], y = q[t * d + j]; if (x == -INF && y == INF) u += w[t]; else P.push_back({x, w[t]}), Q.push_back({y, w[t]}); }
      if (P.empty()) continue;
      sums(P, SP); sums(Q, SQ); const vector<VW>& C = up ? P : Q; double now = double(m) * all;
      // bound of the other half: smallest lo right of the cut (order by hi) or largest hi left of it (order by lo)
      if (up) { suf[s + m - 1] = L[o[m - 1]]; for (i64 i = m - 2; i >= 0; i--) suf[s + i] = std::min(suf[s + i + 1], L[o[i]]); }
      else { suf[s] = H[o[0]]; for (i64 i = 1; i < m; i++) suf[s + i] = std::max(suf[s + i - 1], H[o[i]]); }
      float last = NAN; i64 from = 0;
      for (const VW& cv : C) { float c = cv.v; if (c == last || c == INF || c == -INF) continue; last = c; i64 a;
        if (up) a = std::lower_bound(o + from, o + m, c, [&](i32 i, float z) { return H[i] < z; }) - o; else a = std::upper_bound(o + from, o + m, c, [&](float z, i32 i) { return z < L[i]; }) - o;
        from = a; if (a < least || m - a < least) continue;
        float maxL = up ? H[o[a - 1]] : suf[s + a - 1], minR = up ? suf[s + a] : L[o[a]];
        double nl = SP[std::upper_bound(P.begin(), P.end(), VW{maxL, 0}) - P.begin()], nr = SQ.back() - SQ[std::lower_bound(Q.begin(), Q.end(), VW{minR, 0}) - Q.begin()];   // weight of the queries that still meet the left, the right half
        double save = now - (double(a) * (u + nl) + double(m - a) * (u + nr)); if (save > B.save + 1e-12 * now) B.save = save, B.key = int(h), B.at = a; } }
    return B;
  }
  void go(i64 s, i64 e, const vector<i32>& act, int depth) {
    if (e - s < 2 * least) { leaf(s, e); return; }
    if (act.empty()) { blind += e - s; leaf(s, e); return; }
    Best B = best(s, e, act); if (B.key < 0) { blind += e - s; leaf(s, e); return; }
    cuts++; gain += B.save; const vector<i32>& o = ord[B.key]; for (i64 i = s; i < s + B.at; i++) left[o[i]] = 1; for (i64 i = s + B.at; i < e; i++) left[o[i]] = 0;
    for (auto& O : ord) { i64 a = s, b = 0; for (i64 i = s; i < e; i++) { i32 r = O[i]; if (left[r]) O[a++] = r; else tmp[b++] = r; } std::copy(tmp.begin(), tmp.begin() + b, O.begin() + a); }
    i64 mid = s + B.at; vector<float> l1(d, INF), h1(d, -INF), l2(d, INF), h2(d, -INF);
    for (int j = 0; j < d; j++) { const float *L = lo + j * n, *H = hi + j * n; const i32* g = ord.back().data(); float a = INF, b = -INF; for (i64 i = s; i < mid; i++) a = std::min(a, L[g[i]]), b = std::max(b, H[g[i]]); l1[j] = a; h1[j] = b; a = INF; b = -INF; for (i64 i = mid; i < e; i++) a = std::min(a, L[g[i]]), b = std::max(b, H[g[i]]); l2[j] = a; h2[j] = b; }
    vector<i32> A, C; for (i32 t : act) { bool x = true, y = true; for (int j = 0; j < d; j++) { float P = p[t * d + j], Q = q[t * d + j]; x = x && l1[j] <= Q && h1[j] >= P; y = y && l2[j] <= Q && h2[j] >= P; } if (x) A.push_back(t); if (y) C.push_back(t); }
    go(s, mid, A, depth + 1); go(mid, e, C, depth + 1);
  }
};
extern "C" {
// sorted: h orders of the records (by hi for a lower limit, by lo for an upper limit); keyj, keyup describe them; general: the general order. Returns the number of blocks; perm (n), start (at most n / least + 2 entries) are written; info: cuts, records in parts without a useful cut, saved pairs
i64 tree(i64 n, int d, const float* lo, const float* hi, i64 k, const float* p, const float* q, const double* w, i64 least, int h, const i32* keyj, const i32* keyup, const i32* sorted, const i32* general, i32* perm, i64* start, double* info) {
  Tree T; T.n = n; T.d = d; T.lo = lo; T.hi = hi; T.k = k; T.p = p; T.q = q; T.w = w; T.least = least; T.left.assign(n, 0); T.tmp.resize(n); T.suf.resize(n); T.perm.reserve(n);
  for (int a = 0; a < h; a++) { T.keys.push_back({keyj[a], keyup[a] != 0}); T.ord.emplace_back(sorted + a * n, sorted + (a + 1) * n); } T.ord.emplace_back(general, general + n);
  vector<i32> act(k); std::iota(act.begin(), act.end(), 0); T.go(0, n, act, 0); T.start.push_back(n);
  std::copy(T.perm.begin(), T.perm.end(), perm); std::copy(T.start.begin(), T.start.end(), start); info[0] = double(T.cuts); info[1] = double(T.blind); info[2] = T.gain; info[3] = double(T.leafsize.size()); return i64(T.start.size()) - 1;
}
}
