// Regression 20261127-estimate-double-radius-range (record:
// cases/20261127-estimate-double-radius-range.json). Review P4-REVIEW F-3
// (docs/reviews/P4-REVIEW-owner-model.md).
//
// Sec 6.2 (arXiv 2611.34911v1, l.1486, l.1490-1494): Estimate forms the power-of-two multiples
// T^2 w, H d, (H + j) Delta and Z = 4 Delta + a only to compare them. For double weights these
// auxiliary quantities were formed by doublings in double and the run threw
// std::overflow_error("scaled length overflows double") once one of them left the double range,
// although every distance of the sample is far below DBL_MAX. The overflow rule
// (correctness-review 2a) allows std::overflow_error only when a tentative path length d[u] + w
// reaches the sentinel; an auxiliary quantity must be exact or saturate. Research note Q-06
// decides that power-of-two factors are held as (value, exponent) pairs.
//
// Expected values come from the exact dyadic arithmetic of
// tests/property/paper/exact_dyadic_support.hpp (big integers, no rounding) and from hand
// derivations written next to each check, never from a run of the implementation.

#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <span>
#include <vector>

#include "paper/model/random.hpp"
#include "paper/pivots/estimate.hpp"
#include "property/paper/exact_dyadic_support.hpp"
#include "sssp/graph.hpp"
#include "support/floyd_warshall.hpp"

using sssp::Edge;
using sssp::kNoVertex;
using sssp::Vertex;
using sssp::paper::model::WordRng;
using sssp::paper::pivots::bound_at_least;
using sssp::paper::pivots::check_estimate;
using sssp::paper::pivots::Demand;
using sssp::paper::pivots::estimate;
using sssp::paper::pivots::EstimateTrace;
using sssp::paper::pivots::kDisconnected;
using sssp::paper::pivots::pow2_multiple_at_least;
using sssp::paper::pivots::scaled_at_least;
using sssp::paper::pivots::TableBound;
using sssp::paper::pivots::within_radius;

namespace ex = sssp::test::exact;

namespace {

using D = double;
constexpr D kMax = std::numeric_limits<D>::max();
constexpr D kTiny = std::numeric_limits<D>::denorm_min();

std::vector<Demand> all_pairs(std::size_t t) {
  std::vector<Demand> q;
  for (Vertex x = 0; x < t; ++x) {
    for (Vertex y = x + 1; y < t; ++y) q.push_back({x, y});
  }
  return q;
}

/// The F-3 instance: complete graph on t = 70 pivots, weight 1e300 (1 + U 2^-52) with U the top
/// 52 bits of the xorshift64 (13, 7, 17) sequence seeded with 12345. 1 + U 2^-52 is exact; the
/// product with 1e300 is rounded once, which only fixes the input.
std::vector<Edge<D>> f3_sample(std::size_t t) {
  std::uint64_t x = 12345;
  std::vector<Edge<D>> s;
  for (Vertex u = 0; u < t; ++u) {
    for (Vertex v = u + 1; v < t; ++v) {
      x ^= x << 13U;
      x ^= x >> 7U;
      x ^= x << 17U;
      const auto mant = static_cast<double>(x >> 12U);
      s.push_back({u, v, 1e300 * (1.0 + std::ldexp(mant, -52))});
    }
  }
  return s;
}

}  // namespace

TEST_CASE("20261127-estimate-double-radius-range: minimised t = 2, one edge of 1e300",
          "[regression][estimate]") {
  // t = 2: T = 8 (tau = 3), top scale ell = 2 tau + 1 = 7, H = 2^25 >= 32^5 = 2^25. The radius
  // threshold at the top scale is (H + j) 2^7 1e300 >= 2^32 1e300 > DBL_MAX, the old code threw.
  const std::vector<Edge<D>> s{{0, 1, 1e300}};
  const std::vector<Demand> q{{0, 1}};
  WordRng rng(7);
  EstimateTrace<D> tr;
  const auto r = estimate<D>(2, s, q, rng, {}, &tr);
  REQUIRE(tr.constants.tau == 3);
  REQUIRE(tr.constants.ell == 7);
  REQUIRE(tr.constants.eta == 25);
  const std::vector<std::vector<D>> dist{{0.0, 1e300}, {1e300, 0.0}};
  CHECK(check_estimate<D>(2, s, q, r, dist).empty());
  // Hand derivation: one band with anchor a = 1e300; the radius at scale i is
  // 2^i a (1 + j/H) >= a = d(0, 1), so the first center covers both vertices at every scale,
  // there is one part per scale, and the demand's lowest common part is the finest one (i = 0).
  REQUIRE(tr.bands.size() == 1);
  REQUIRE(tr.bands[0].scales.size() == 8);
  for (const auto& sc : tr.bands[0].scales) {
    REQUIRE(sc.center.size() == 2);
    CHECK(sc.center[0] == sc.order[0]);
    CHECK(sc.center[1] == sc.order[0]);
  }
  REQUIRE(r.index[0] != kDisconnected);
  CHECK(r.table.at(r.index[0]).anchor == 1e300);
  CHECK(r.table.at(r.index[0]).scale == 0);
}

TEST_CASE("20261127-estimate-double-radius-range: radius tests beyond the double range",
          "[regression][estimate]") {
  // Each line: H d <= (H + j) 2^scale a decided by hand; ex::exact_within_radius (big integers)
  // confirms the hand value, and the library must agree.
  const std::vector<std::uint64_t> j0(4, 0);  // eta = 256, j = 0
  std::vector<std::uint64_t> jhalf(4, 0);     // j = H / 2 = 2^255
  jhalf[3] = std::uint64_t{1} << 63U;
  struct Case {
    D d;
    D a;
    unsigned scale;
    unsigned eta;
    std::span<const std::uint64_t> j;
    bool expected;
  };
  const std::vector<std::uint64_t> j51(1, 0);  // eta = 51, j = 0 (H of t = 70)
  const std::vector<Case> cases{
      // 2^51 1e300 <= 2^51 2^25 1e300.
      {1e300, 1e300, 25, 51, j51, true},
      // Delta = 2^1023 < DBL_MAX = 2^1024 - 2^971: d > R.
      {kMax, 0x1p1000, 23, 256, j0, false},
      // Delta = 2^1024 > DBL_MAX: the threshold is not a double, d < R.
      {kMax, 0x1p1000, 24, 256, j0, true},
      // Closed test at equality: H DBL_MAX <= H DBL_MAX.
      {kMax, kMax, 0, 256, j0, true},
      // (H + H/2) 2^1022 = H 1.5 2^1022 = H 0x1.8p1022: equality, then one ulp above.
      {0x1.8p1022, 0x1p1000, 22, 256, jhalf, true},
      {std::nextafter(0x1.8p1022, kMax), 0x1p1000, 22, 256, jhalf, false},
      // Subnormal lengths: H d with d = 2 2^-1074 against H 1.5 2^-1074, then against H 3 2^-1074.
      {2 * kTiny, kTiny, 0, 256, jhalf, false},
      {2 * kTiny, kTiny, 1, 256, jhalf, true},
      {kTiny, kTiny, 0, 256, j0, true},
  };
  for (std::size_t k = 0; k < cases.size(); ++k) {
    const auto& c = cases[k];
    INFO("case " << k);
    REQUIRE(ex::exact_within_radius(c.d, c.a, c.scale, c.eta, c.j) == c.expected);
    CHECK(within_radius<D>(c.d, c.a, c.scale, c.eta, c.j) == c.expected);
  }
  // The other scaled tests share the representation. Z = 4 2^300 DBL_MAX + DBL_MAX >= DBL_MAX;
  // 2^100 DBL_MAX >= 2^99 DBL_MAX + DBL_MAX = Z(DBL_MAX, 97); 2 DBL_MAX >= DBL_MAX.
  CHECK(bound_at_least<D>(TableBound<D>{kMax, 300}, kMax));
  CHECK(scaled_at_least<D>(kMax, 100, TableBound<D>{kMax, 97}));
  CHECK(pow2_multiple_at_least<D>(kMax, 1, kMax));
  CHECK_FALSE(pow2_multiple_at_least<D>(0x1p-1000, 1, 0x1.0000000000001p-999));
}

TEST_CASE("20261127-estimate-double-radius-range: F-3 instance (t = 70, weights near 1e300)",
          "[regression][estimate]") {
  constexpr std::size_t kT = 70;
  const auto s = f3_sample(kT);
  const auto q = all_pairs(kT);
  const auto dist = sssp::test::floyd_warshall<D>(kT, s);
  // Every weight lies in [1e300, 2e300), so a path of two edges is longer than any edge and the
  // sample distances are the edge weights themselves: no rounding enters the reference.
  for (const auto& e : s) REQUIRE(dist[e.u][e.v] == e.weight);
  WordRng rng(7);
  EstimateTrace<D> tr;
  const auto r = estimate<D>(kT, s, q, rng, {}, &tr);
  CHECK(check_estimate<D>(kT, s, q, r, dist).empty());
  // T = 512 > 2: all weights form one band and no edge is contracted (T^2 w >= a for all w).
  REQUIRE(tr.bands.size() == 1);
  const auto& b = tr.bands[0];
  REQUIRE(b.num_quotient_vertices == kT);
  const auto qd = sssp::test::floyd_warshall<D>(kT, b.quotient_edges);
  // Lemma 6.6: the center of z is the first center c in the order with H d(c, z) <= (H + j)
  // Delta, decided here exactly. The library rounds the additions of (H + j) Delta; a pair whose
  // H d lies within that rounding band could legally go either way, so the instance is required
  // not to contain one (checked, not assumed).
  std::size_t near = 0;
  for (const auto& sc : b.scales) {
    const ex::Dyadic rhs = ex::radius_rhs(b.anchor, sc.scale, tr.constants.eta, sc.j);
    const std::uint64_t adds = ex::BigUint::from_words(sc.j).popcount() + 1;
    for (Vertex z = 0; z < kT; ++z) {
      Vertex first = kNoVertex;
      for (const auto c : sc.order) {
        const ex::Dyadic lhs = ex::radius_lhs(qd[c][z], tr.constants.eta);
        if (ex::in_rounding_band(lhs, rhs, adds)) ++near;
        if (first == kNoVertex && ex::compare(lhs, rhs) <= 0) first = c;
      }
      INFO("scale " << sc.scale << " vertex " << z);
      CHECK(sc.center[z] == first);
    }
  }
  CHECK(near == 0);
}
