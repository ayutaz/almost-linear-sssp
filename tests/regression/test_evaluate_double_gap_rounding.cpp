// Regression 20261127-evaluate-double-gap-rounding (record:
// cases/20261127-evaluate-double-gap-rounding.json): counterexample 4.2 of
// docs/reviews/P4-REVIEW-local.md and finding F-1 of docs/reviews/P4-REVIEW-hierarchy.md.
//
// Both are valid double inputs on which Evaluate (Sec 4.3, Lemma 4.6) returns a distance BELOW
// the true one. Cause (F-1): Sec 4.2 forms each F distance as (rd(a) - rd(l)) + (rd(b) - rd(l))
// from root distances rd of the link forest F (D-15). F is rooted at state 0, so a long link
// near the root makes every rd large; rd(a) is a rounded sum, the difference loses the bits
// below ulp(rd), and the gap g(i, j) of Lemma 4.4 falls below the certified walk. The
// supplemental offer max{b, z + S(i) + g(i, j)} of Alg 2 l.6 (Sec 4.3 l.824-831) is then below
// delta at a protected state, which emits it. With supplemental offers off (D-14) both inputs
// are exact.
//
// Expected values come from the inputs alone: a single edge, or sums that are exact in double
// (checked with Python's fractions.Fraction, tests/python/reference/exact_sssp.py).

#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <vector>

#include "paper/hierarchy/evaluate.hpp"
#include "paper/hierarchy/ordered_hierarchy.hpp"
#include "paper/hierarchy/reference_hierarchy.hpp"
#include "paper/local/local_hierarchy.hpp"
#include "sssp/graph.hpp"

namespace {

using sssp::CsrGraph;
using sssp::Edge;
using sssp::Vertex;

constexpr double kInf = sssp::WeightTraits<double>::infinity();

std::vector<double> least_emissions(const CsrGraph<double>& g,
                                    sssp::paper::SeededOrderedHierarchy<double> s,
                                    bool supplemental = true) {
  const auto valid = sssp::paper::validate_seeded_ordered_hierarchy(s, g);
  INFO(valid.summary());
  REQUIRE(valid.ok());
  sssp::paper::EvalOptions<double> opt;
  opt.supplemental_offers = supplemental;
  const auto r = sssp::paper::evaluate(s, opt);
  std::vector<double> best(g.num_vertices(), kInf);
  for (const auto& [x, v] : r.emissions) {
    const Vertex p = s.hierarchy.projection[x];
    if (v < best[p]) best[p] = v;
  }
  return best;
}

sssp::paper::SeededOrderedHierarchy<double> alg4(const CsrGraph<double>& g, Vertex src) {
  const auto lh = sssp::paper::local_hierarchy(g);  // Mode A base case (k <= 2 L_k^4)
  return {lh.hierarchy, {{src, 0.0}}, {{lh.native_entry[src], 0.0}}};
}

}  // namespace

TEST_CASE("20261127-evaluate-double-gap-rounding: P4-REVIEW-local 4.2 (Alg 4 base case)",
          "[regression][paper]") {
  // Path 0 - 1 - 2 - 3 - 4, source 3. d(4) = w(3, 4) is one edge; d(2) = w(2, 3) and
  // d(1) = w(1, 2) + w(2, 3) are exact in double (Fraction); d(0) is not representable and is
  // checked against the k eps d* bound with k = 3 hops.
  const double w01 = 0x1.cbd40160a6eap+30;
  const double w12 = 0x1.46b72a0c9e398p-2;
  const double w23 = 0x1.3333afd471754p-3;
  const double w34 = 0x1.4ce38b1935768p-3;
  const std::vector<Edge<double>> edges{{0, 1, w01}, {1, 2, w12}, {2, 3, w23}, {3, 4, w34}};
  const auto g = CsrGraph<double>::from_edges(5, edges);
  for (const bool supplemental : {true, false}) {
    INFO("supplemental offers " << supplemental);
    const auto got = least_emissions(g, alg4(g, 3), supplemental);
    CHECK(got[4] == w34);  // 0.1625433795040252, was 0.16254329681396484
    CHECK(got[3] == 0.0);
    CHECK(got[2] == w23);
    CHECK(got[1] == w12 + w23);  // exact: 0.4690590197476362
    // d*(0) = w01 + w12 + w23 (Fraction); 3 hops, eps = 2^-52.
    const long double exact0 = static_cast<long double>(w01) + w12 + w23;
    CHECK(std::abs(static_cast<long double>(got[0]) - exact0) <= 3 * 0x1p-52L * exact0);
  }
}

TEST_CASE("20261127-evaluate-double-gap-rounding: P4-REVIEW-hierarchy F-1 (2^53 path)",
          "[regression][paper]") {
  // Path 0 -2^53- 1 -2- 2 -3- 3, source 1: the exact distances 2^53, 0, 2, 5 are all doubles,
  // and every sum along a shortest path is exact.
  const double big = 0x1p53;
  const std::vector<Edge<double>> edges{{0, 1, big}, {1, 2, 2.0}, {2, 3, 3.0}};
  const auto g = CsrGraph<double>::from_edges(4, edges);
  const std::vector<double> want{big, 0.0, 2.0, 5.0};
  SECTION("threshold-SCC reference hierarchy (c0 = 1), both arc directions") {
    sssp::paper::StateGraph<double> d;
    d.num_states = 4;
    for (const auto& e : edges) {
      d.arcs.push_back({e.u, e.v, e.weight});
      d.arcs.push_back({e.v, e.u, e.weight});
    }
    auto h = sssp::paper::build_threshold_scc_hierarchy<double>(std::move(d), {0, 1, 2, 3});
    sssp::paper::SeededOrderedHierarchy<double> s{std::move(h), {{1, 0.0}}, {{1, 0.0}}};
    CHECK(least_emissions(g, s) == want);  // was {2^53, 0, 2, 4}
  }
  SECTION("Alg 4 base case (Mode A)") {
    CHECK(least_emissions(g, alg4(g, 1)) == want);
  }
}
