// Sec 6.2 (arXiv 2611.34911v1, l.1486, l.1490-1494): the power-of-two scaled tests of Estimate on
// double lengths from about 1e-300 to 1e300 (task P3-ESTIMATE-RADIUS-DOUBLE, review F-3, Q-06).
//
// Reference: exact dyadic arithmetic in big integers (exact_dyadic_support.hpp). The library
// forms H d and 2^k lambda exactly and the sums (H + j) Delta and 4 Delta + a by rounded
// additions (estimate.hpp). Its decision therefore has to equal the exact decision
//   - always, when every partial sum is a double (checked per case: the bits of (H + j) M_a,
//     M_a the integer mantissa of a, span at most 53 positions), ties included;
//   - otherwise outside the band of n 2^-52 relative error around the exact sum, n the number of
//     rounded additions (popcount(j) + 1, or 1 for Z); inside the band either answer is legal.
// No call may throw for finite inputs: the scaled values exceed DBL_MAX by far on most cases.

#include <algorithm>
#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <span>
#include <vector>

#include "exact_dyadic_support.hpp"
#include "paper/model/random.hpp"
#include "paper/pivots/estimate.hpp"
#include "sssp/graph.hpp"
#include "support/floyd_warshall.hpp"
#include "support/prng.hpp"

using sssp::Edge;
using sssp::kNoVertex;
using sssp::Vertex;
using sssp::WeightTraits;
using sssp::paper::model::WordRng;
using sssp::paper::pivots::bound_at_least;
using sssp::paper::pivots::check_estimate;
using sssp::paper::pivots::Demand;
using sssp::paper::pivots::estimate;
using sssp::paper::pivots::EstimateTrace;
using sssp::paper::pivots::pow2_multiple_at_least;
using sssp::paper::pivots::scaled_at_least;
using sssp::paper::pivots::TableBound;
using sssp::paper::pivots::within_radius;

namespace ex = sssp::test::exact;

namespace {

using D = double;
constexpr D kMax = std::numeric_limits<D>::max();
constexpr int kMinExp = -997;  // 2^-997 ~ 7.5e-301
constexpr int kMaxExp = 996;   // 2^996 ~ 6.7e299, mantissa up to 2: below 1.4e300

/// A double in [2^kMinExp, 2^(kMaxExp+1)): a random exponent and either a full 53-bit mantissa
/// or a short one (1 to 3 significant bits) so that exact sums occur.
D wide_double(sssp::test::SplitMix64& g) {
  const auto e = static_cast<int>(g.between(0, kMaxExp - kMinExp)) + kMinExp;
  const bool short_mantissa = g.below(3) == 0;
  const std::uint64_t m = short_mantissa
                              ? 4 + g.below(4)
                              : (std::uint64_t{1} << 52U) | g.below(std::uint64_t{1} << 52U);
  const int bits = short_mantissa ? 2 : 52;
  return std::ldexp(static_cast<D>(m), e - bits);
}

/// j < 2^eta as little-endian words, in one of four shapes.
std::vector<std::uint64_t> draw_j(sssp::test::SplitMix64& g, unsigned eta) {
  std::vector<std::uint64_t> j((eta + 63) / 64, 0);
  if (eta == 0) return j;
  const auto set = [&](unsigned b) { j[b / 64] |= std::uint64_t{1} << (b % 64); };
  switch (g.below(4)) {
    case 0:  // j = 0
      break;
    case 1:  // uniform
      for (unsigned b = 0; b < eta; ++b) {
        if ((g.next() & 1U) != 0) set(b);
      }
      break;
    case 2: {  // bits only among the top 49 positions below eta
      const unsigned lo = eta > 49 ? eta - 49 : 0;
      for (unsigned b = lo; b < eta; ++b) {
        if ((g.next() & 1U) != 0) set(b);
      }
      break;
    }
    default:  // a single bit
      set(static_cast<unsigned>(g.below(eta)));
      break;
  }
  return j;
}

/// 1 + j / H rounded to a double (the top 53 bits of j), only used to aim d near the threshold.
D one_plus_ratio(std::span<const std::uint64_t> j, unsigned eta) {
  D f = 1.0;
  const unsigned lo = eta > 60 ? eta - 60 : 0;
  for (unsigned b = lo; b < eta; ++b) {
    if (((j[b / 64] >> (b % 64)) & 1U) != 0) f += std::ldexp(1.0, static_cast<int>(b - eta));
  }
  return f;
}

D step_ulps(D x, int k) {
  for (; k > 0; --k) x = std::nextafter(x, kMax);
  for (; k < 0; ++k) x = std::nextafter(x, 0.0);
  return x;
}

/// True iff every partial sum of (H + j) Delta is a double: the one bits of (H + j) M_a span at
/// most 53 positions (each partial sum is M_a times a subset of the bits of H + j).
bool sums_exact(const ex::BigUint& hj, D a) {
  const ex::Dyadic da = ex::dyadic(a);
  const std::size_t span_hj = hj.bit_length() - hj.lowest_bit();
  const std::size_t span_a = da.m.bit_length() - da.m.lowest_bit();
  return span_hj + span_a <= 53;
}

std::vector<Demand> all_pairs(std::size_t t) {
  std::vector<Demand> q;
  for (Vertex x = 0; x < t; ++x) {
    for (Vertex y = x + 1; y < t; ++y) q.push_back({x, y});
  }
  return q;
}

}  // namespace

TEST_CASE("within_radius on doubles from 1e-300 to 1e300 equals the exact rational test",
          "[estimate][property]") {
  sssp::test::SplitMix64 g(20261127);
  const std::vector<unsigned> etas{0, 1, 25, 51, 63, 64, 65, 128, 255, 256};
  std::size_t asserted = 0;
  std::size_t exact_cases = 0;
  std::size_t ties = 0;
  std::size_t near = 0;
  constexpr std::size_t kCases = 12000;
  for (std::size_t n = 0; n < kCases; ++n) {
    const D a = wide_double(g);
    const unsigned eta =
        g.below(4) == 0 ? static_cast<unsigned>(g.below(257)) : etas[g.below(etas.size())];
    const auto scale = static_cast<unsigned>(g.below(131));
    const auto j = draw_j(g, eta);
    D d = wide_double(g);
    if (g.below(3) != 0) {  // aim at the threshold 2^scale a (1 + j/H), then move a few ulps
      const D aim = std::ldexp(a, static_cast<int>(scale)) * one_plus_ratio(j, eta);
      if (std::isfinite(aim)) d = step_ulps(aim, static_cast<int>(g.below(7)) - 3);
    }
    const ex::BigUint hj = ex::h_plus_j(eta, j);
    const ex::Dyadic lhs = ex::radius_lhs(d, eta);
    const ex::Dyadic rhs = ex::radius_rhs(a, scale, eta, j);
    const bool exact = ex::compare(lhs, rhs) <= 0;
    const bool got = within_radius<D>(d, a, scale, eta, j);  // must not throw
    INFO("case " << n << ": d = " << d << ", a = " << a << ", scale = " << scale
                 << ", eta = " << eta);
    if (sums_exact(hj, a)) {
      ++exact_cases;
      if (ex::compare(lhs, rhs) == 0) ++ties;
      ++asserted;
      CHECK(got == exact);
    } else if (!ex::in_rounding_band(lhs, rhs, hj.popcount())) {
      ++asserted;
      CHECK(got == exact);
    } else {
      ++near;
    }
  }
  INFO("asserted " << asserted << ", exact sums " << exact_cases << ", ties " << ties
                   << ", in the rounding band " << near);
  // The case mix is meant to exercise all three regimes; guard against a silent drift. Two thirds
  // of the cases aim within 3 ulps of the threshold, so a large share (about a third, measured)
  // lands in the rounding band of a non-exact sum and is not asserted.
  CHECK(exact_cases >= kCases / 10);
  CHECK(ties >= 100);
  CHECK(asserted >= kCases / 2);
}

TEST_CASE("bound_at_least, scaled_at_least and pow2_multiple_at_least on wide doubles",
          "[estimate][property]") {
  sssp::test::SplitMix64 g(611);
  std::size_t asserted = 0;
  constexpr std::size_t kCases = 12000;
  for (std::size_t n = 0; n < kCases; ++n) {
    const D a = wide_double(g);
    // A quarter of the scales exceed 1024, so that Z = 2^(scale+2) a + a adds two values whose
    // exponents differ by more than the double range (the alignment must shift the smaller one).
    const auto scale = static_cast<unsigned>(g.below(4) == 0 ? 1000 + g.below(3000) : g.below(300));
    const auto k = static_cast<unsigned>(g.below(400));
    D x = wide_double(g);
    const ex::Dyadic z = ex::table_value(a, scale);
    INFO("case " << n << ": a = " << a << ", scale = " << scale << ", k = " << k << ", x = " << x);
    // d <= Z: Z is one rounded addition (n = 1).
    {
      const D aim = std::ldexp(a, static_cast<int>(scale) + 2) + a;
      const D d = (g.below(2) == 0 && std::isfinite(aim))
                      ? step_ulps(aim, static_cast<int>(g.below(5)) - 2)
                      : x;
      const ex::Dyadic dd = ex::dyadic(d);
      const bool got = bound_at_least<D>(TableBound<D>{a, scale}, d);
      if (!ex::in_rounding_band(dd, z, 1)) {
        ++asserted;
        CHECK(got == (ex::compare(dd, z) <= 0));
      }
    }
    // 2^k lambda >= Z.
    {
      const ex::Dyadic lam = ex::times_pow2(ex::dyadic(x), k);
      const bool got = scaled_at_least<D>(x, k, TableBound<D>{a, scale});
      if (!ex::in_rounding_band(lam, z, 1)) {
        ++asserted;
        CHECK(got == (ex::compare(lam, z) >= 0));
      }
    }
    // 2^k lambda >= d: both sides exact, ties included (d aimed at 2^k lambda when finite).
    {
      const D aim = std::ldexp(x, static_cast<int>(k));
      const D d = std::isfinite(aim) && g.below(2) == 0
                      ? step_ulps(aim, static_cast<int>(g.below(3)) - 1)
                      : a;
      const bool got = pow2_multiple_at_least<D>(x, k, d);
      ++asserted;
      CHECK(got == (ex::compare(ex::times_pow2(ex::dyadic(x), k), ex::dyadic(d)) >= 0));
    }
  }
  CHECK(asserted >= kCases * 2);
}

TEST_CASE("estimate on samples scaled into 1e-300 .. 1e300: Lemma 6.6 and 6.7(1) exactly",
          "[estimate][property]") {
  // Weights k 2^E with k in [1, 2^20] and one exponent E per instance: every path length is an
  // integer multiple of 2^E below 2^53 2^E, so the sample and quotient distances are exact for
  // Floyd-Warshall and for the library's search alike, and only the scaled tests can round.
  std::size_t near = 0;
  std::size_t checked = 0;
  for (std::uint64_t seed = 1; seed <= 60; ++seed) {
    sssp::test::SplitMix64 g(seed * 7919);
    const std::size_t t = 2 + g.below(14);
    // Odd seeds: E anywhere in [-1000, 975]; even seeds: E in [960, 1000], where 2^(ell + eta)
    // times the weights leaves the double range (ell + eta >= 32 for t >= 2) while every distance,
    // below t 15 2^15 2^E < 2^23 2^E, stays a double.
    const int e = seed % 2 == 1 ? static_cast<int>(g.between(0, 975 + 1000)) - 1000
                                : static_cast<int>(g.between(960, 1000));
    std::vector<Edge<D>> s;
    const std::size_t m = t + g.below(2 * t);
    for (std::size_t i = 0; i < m; ++i) {
      const auto u = static_cast<Vertex>(g.below(t));
      auto v = static_cast<Vertex>(g.below(t));
      if (u == v) v = static_cast<Vertex>((v + 1) % t);
      // Several decades so that several bands and contractions occur.
      const std::uint64_t k = (1 + g.below(15)) << (5 * g.below(4));
      s.push_back({u, v, std::ldexp(static_cast<D>(k), e)});
    }
    const auto q = all_pairs(t);
    const auto dist = sssp::test::floyd_warshall<D>(t, s);
    WordRng rng(seed * 31 + 5);
    EstimateTrace<D> tr;
    const auto r = estimate<D>(t, s, q, rng, {}, &tr);  // must not throw
    INFO("seed " << seed << ", t = " << t << ", E = " << e);
    CHECK(check_estimate<D>(t, s, q, r, dist).empty());
    for (const auto& b : tr.bands) {
      const std::size_t nq = b.num_quotient_vertices;
      const auto qd = sssp::test::floyd_warshall<D>(nq, b.quotient_edges);
      for (const auto& sc : b.scales) {
        const ex::Dyadic rhs = ex::radius_rhs(b.anchor, sc.scale, tr.constants.eta, sc.j);
        const ex::BigUint hj = ex::h_plus_j(tr.constants.eta, sc.j);
        const bool exact_sum = sums_exact(hj, b.anchor);
        for (Vertex z = 0; z < nq; ++z) {
          // Lemma 6.6: the first center in the order whose exact radius test holds.
          Vertex first = kNoVertex;
          bool ambiguous = false;
          for (const auto c : sc.order) {
            if (qd[c][z] == WeightTraits<D>::infinity()) continue;
            const ex::Dyadic lhs = ex::radius_lhs(qd[c][z], tr.constants.eta);
            if (!exact_sum && ex::in_rounding_band(lhs, rhs, hj.popcount())) {
              ambiguous = true;
              break;
            }
            if (ex::compare(lhs, rhs) <= 0) {
              first = c;
              break;
            }
          }
          if (ambiguous) {
            ++near;
            continue;
          }
          ++checked;
          CHECK(sc.center[z] == first);
        }
      }
    }
  }
  INFO("checked " << checked << ", in the rounding band " << near);
  CHECK(checked > 1000);
  CHECK(near * 100 <= checked);
}
