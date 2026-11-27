// Regression 20261127-evaluate-range-copies (record: cases/20261127-evaluate-range-copies.json),
// counterexample 4.1 of docs/reviews/P4-REVIEW-local.md.
//
// Valid uint64 input: a 36-vertex tree (edge list below), source 12. Every distance fits: the
// largest d(v) is 7,712,470,701,050,284,574 (about 2^62.7) and the largest d[u] + w over all
// edges is 15,424,941,402,100,569,127, both below the sentinel 2^64 - 1 (checked below with
// 128-bit arithmetic). Exact reference: tests/python/reference/exact_sssp.py (Dijkstra and
// Bellman-Ford over Fraction agree); the baseline binary-heap Dijkstra returns the same values.
//
// Algorithm 4 with the Mode B parameters LocalHierarchyParams{1, 1, 35} takes the radial branch
// (Sec 5.1-5.4). Vertices 10..28 lie in shell 1 and vertices 2..9 in shell 0, so the lower
// inward copy of vertex 20 can be reached only by going in to shell 0 and coming back out
// (Sec 5.2; Lemma 5.7 l.1105-1107 allows a phase copy a constrained distance above the physical
// distance). That constrained distance, 18,450,625,144,758,603,735, exceeds 2^64 - 1. Before the
// fix Evaluate threw std::overflow_error("state 70 received only offers beyond the range ...")
// although the native copies of vertex 20 emit its exact distance.
//
// Expected behaviour (lead decision Q-83, extension of D-23): a state whose only offers lie
// beyond the range stays at +infinity; std::overflow_error is raised only if a vertex has no
// emitted copy while some copy received such an offer (the true distance of that vertex may not
// be representable). Here every vertex has an emitted copy, so the least emission per vertex is
// the exact distance. When the true distance itself reaches the sentinel, std::overflow_error is
// still raised (never a silent "unreachable"); the last test cases pin that.
//
// The [slow] case is the same gadget at the paper's constants (Mode A, k = 209953, review 4.1
// "With the paper's constants"): w(1, 2) = 2^41 and a chain of weight-1 edges from vertex 0
// through 36, 37, ..., 209952.

#include <algorithm>
#include <catch2/catch_test_macros.hpp>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

#include "paper/hierarchy/evaluate.hpp"
#include "paper/hierarchy/ordered_hierarchy.hpp"
#include "paper/local/local_hierarchy.hpp"
#include "sssp/baseline.hpp"
#include "sssp/graph.hpp"
#include "sssp/result.hpp"

namespace {

using W = std::uint64_t;
using sssp::CsrGraph;
using sssp::Edge;
using sssp::Vertex;
using u128 = unsigned __int128;

constexpr W kInf = sssp::WeightTraits<W>::infinity();
constexpr sssp::paper::LocalHierarchyParams kReviewParams{1, 1, 35};

/// The minimised tree of review 4.1 (u, v, w); `w12` is the length of edge {1, 2} and `w1920`
/// that of edge {19, 20}.
std::vector<Edge<W>> gadget(W w12 = 29734300731892ULL, W w1920 = 7712470701050284560ULL) {
  return {
      {0, 1, 1},   {1, 2, w12},
      {2, 3, 1},   {3, 4, 1},
      {4, 5, 1},   {5, 6, 1},
      {6, 7, 1},   {7, 8, 1},
      {8, 9, 1},   {9, 10, 2452652296178016055ULL},
      {10, 11, 1}, {11, 12, 2916424925676143528ULL},
      {12, 13, 1}, {13, 14, 1},
      {14, 15, 1}, {15, 16, 1},
      {16, 17, 1}, {17, 18, 1},
      {18, 19, 1}, {19, 20, w1920},
      {20, 21, 1}, {21, 22, 1},
      {22, 23, 1}, {23, 24, 1},
      {24, 25, 1}, {25, 26, 1},
      {18, 27, 1}, {26, 28, 1},
      {15, 29, 1}, {9, 30, 1},
      {24, 31, 1}, {14, 32, 1},
      {13, 33, 1}, {18, 34, 1},
      {17, 35, 1},
  };
}

/// Exact distances from vertex 12 (exact_sssp.py, Fraction arithmetic).
const std::vector<W> kExactFrom12{
    5369106956154891484ULL,
    5369106956154891483ULL,
    5369077221854159591ULL,
    5369077221854159590ULL,
    5369077221854159589ULL,
    5369077221854159588ULL,
    5369077221854159587ULL,
    5369077221854159586ULL,
    5369077221854159585ULL,
    5369077221854159584ULL,
    2916424925676143529ULL,
    2916424925676143528ULL,
    0,
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    7712470701050284567ULL,
    7712470701050284568ULL,
    7712470701050284569ULL,
    7712470701050284570ULL,
    7712470701050284571ULL,
    7712470701050284572ULL,
    7712470701050284573ULL,
    7,
    7712470701050284574ULL,
    4,
    5369077221854159585ULL,
    7712470701050284572ULL,
    3,
    2,
    7,
    6,
};

/// max over edges {u, v} of d[u] + w (both directions), exact in 128 bits; d finite.
u128 max_tentative(const std::vector<Edge<W>>& edges, const std::vector<W>& d) {
  u128 best = 0;
  for (const auto& e : edges) {
    best = std::max(best, u128{d[e.u]} + e.weight);
    best = std::max(best, u128{d[e.v]} + e.weight);
  }
  return best;
}

/// Seeds the native entry of `src` at 0 (Def 4.2), validates Def 4.1 / 4.2, runs Evaluate and
/// returns the least emission per vertex. Fails if an emission lies below `lower` (the true
/// distance) when `lower` is given.
std::vector<W> least_emissions(const CsrGraph<W>& g, const sssp::paper::LocalHierarchyResult<W>& lh,
                               Vertex src, const std::vector<W>* lower = nullptr) {
  sssp::paper::SeededOrderedHierarchy<W> s{
      lh.hierarchy, {{src, W{0}}}, {{lh.native_entry[src], W{0}}}};
  const auto valid = sssp::paper::validate_seeded_ordered_hierarchy(s, g);
  INFO(valid.summary());
  REQUIRE(valid.ok());
  const auto r = sssp::paper::evaluate(s);
  CHECK(r.diag.fallbacks.empty());
  std::vector<W> best(g.num_vertices(), kInf);
  std::size_t below = 0;
  for (const auto& [x, v] : r.emissions) {
    const Vertex p = lh.hierarchy.projection[x];
    if (lower != nullptr && v < (*lower)[p]) ++below;
    best[p] = std::min(best[p], v);
  }
  CHECK(below == 0);
  return best;
}

sssp::paper::LocalHierarchyResult<W> radial(const CsrGraph<W>& g,
                                            const sssp::paper::LocalHierarchyParams& p) {
  sssp::Diagnostics diag;
  auto lh = sssp::paper::local_hierarchy(g, &diag, p);
  // The radial branch records no FallbackRecord (the base case records one).
  REQUIRE(diag.fallbacks.empty());
  REQUIRE(sssp::paper::local_construction_applies(g.num_vertices(), p));
  return lh;
}

}  // namespace

TEST_CASE("20261127-evaluate-range-copies: radial Alg 4 + Evaluate on the 36-vertex tree",
          "[regression][paper]") {
  const auto edges = gadget();
  const auto g = CsrGraph<W>::from_edges(36, edges);
  // Preconditions, from the independent references only.
  const auto base = sssp::baseline::dijkstra_binary_heap(g, 12);
  REQUIRE(base.dist == kExactFrom12);
  REQUIRE(max_tentative(edges, kExactFrom12) < u128{kInf});

  const auto lh = radial(g, kReviewParams);
  std::vector<W> got;
  REQUIRE_NOTHROW(got = least_emissions(g, lh, 12, &kExactFrom12));
  CHECK(got == kExactFrom12);
}

TEST_CASE("20261127-evaluate-range-copies: every source of the 36-vertex tree",
          "[regression][paper]") {
  // From every source whose sums all fit (the baseline Dijkstra does not throw and every
  // d[u] + w is below the sentinel), the least emission per vertex is the exact distance.
  const auto edges = gadget();
  const auto g = CsrGraph<W>::from_edges(36, edges);
  const auto lh = radial(g, kReviewParams);
  std::size_t checked = 0;
  for (Vertex src = 0; src < 36; ++src) {
    INFO("source " << src);
    std::vector<W> want;
    try {
      want = sssp::baseline::dijkstra_binary_heap(g, src).dist;
    } catch (const std::overflow_error&) {
      continue;
    }
    if (max_tentative(edges, want) >= u128{kInf}) continue;
    std::vector<W> got;
    REQUIRE_NOTHROW(got = least_emissions(g, lh, src, &want));
    CHECK(got == want);
    ++checked;
  }
  CHECK(checked > 0);
}

TEST_CASE("20261127-evaluate-range-copies: a true distance at the sentinel still throws",
          "[regression][paper]") {
  // The same tree with w(19, 20) = 2^64 - 8: d(20) = 7 + 2^64 - 8 = 2^64 - 1, the sentinel, so
  // vertex 20 (and the vertices behind it) has no representable distance. No copy of vertex 20
  // can emit, so Evaluate must raise std::overflow_error, never report "unreachable".
  const auto edges = gadget(29734300731892ULL, kInf - 7);
  const auto g = CsrGraph<W>::from_edges(36, edges);
  REQUIRE_THROWS_AS(sssp::baseline::dijkstra_binary_heap(g, 12), std::overflow_error);
  SECTION("radial, LocalHierarchyParams{1, 1, 35}") {
    const auto lh = radial(g, kReviewParams);
    CHECK_THROWS_AS(least_emissions(g, lh, 12), std::overflow_error);
  }
  SECTION("Mode A base case") {
    const auto lh = sssp::paper::local_hierarchy(g);
    CHECK_THROWS_AS(least_emissions(g, lh, 12), std::overflow_error);
  }
}

TEST_CASE("20261127-evaluate-range-copies: one distance just below the sentinel is exact",
          "[regression][paper]") {
  // Path 0 -1- 1 -(2^64 - 3)- 2 from 0: d(2) = 2^64 - 2 fits, and d[u] + w < 2^64 - 1 on every
  // arc out of a vertex with a smaller distance; the arc 2 -> 1 gives 2^64 - 2 + 2^64 - 3,
  // beyond the range, at a vertex that already emitted.
  const std::vector<Edge<W>> edges{{0, 1, 1}, {1, 2, kInf - 2}};
  const auto g = CsrGraph<W>::from_edges(3, edges);
  const auto lh = sssp::paper::local_hierarchy(g);
  std::vector<W> got;
  REQUIRE_NOTHROW(got = least_emissions(g, lh, 0));
  CHECK(got == std::vector<W>{0, 1, kInf - 1});
}

TEST_CASE("20261127-evaluate-range-copies: the gadget at the paper's constants (k = 209953)",
          "[regression][paper][slow]") {
  // Review 4.1, "With the paper's constants (Mode A)": w(1, 2) = 2^41 gives the same two-shell
  // layout under K = 2^20; the chain 0 - 36 - 37 - ... - 209952 of weight-1 edges lifts k to
  // the first size of the radial branch (k > 2 L_k^4 = 209952).
  constexpr std::size_t k = 209953;
  auto edges = gadget(W{1} << 41);
  edges.push_back({0, 36, 1});
  for (Vertex v = 36; v + 1 < k; ++v) edges.push_back({v, v + 1, 1});
  const auto g = CsrGraph<W>::from_edges(k, edges);
  const auto want = sssp::baseline::dijkstra_binary_heap(g, 12).dist;
  REQUIRE(max_tentative(edges, want) < u128{kInf});
  REQUIRE(*std::max_element(want.begin(), want.end()) == kExactFrom12[28]);
  const auto lh = radial(g, sssp::paper::kPaperLocalParams);
  std::vector<W> got;
  REQUIRE_NOTHROW(got = least_emissions(g, lh, 12, &want));
  CHECK(got == want);
}

TEST_CASE("20261127-evaluate-range-copies: a vertex behind a marked state gets no mark",
          "[regression][paper]") {
  // Path 0 -1- 1 -(2^64 - 2)- 2 -1- 3 from 0 (Mode A base case, one state per vertex). The
  // relaxation 1 -> 2 gives 1 + 2^64 - 2 = 2^64 - 1, the sentinel: state 2 is marked and never
  // emits, so state 3 receives no offer at all and carries no mark. d(2) = 2^64 - 1 and
  // d(3) = 2^64 do not fit: std::overflow_error (rule (a) of Q-83), never "unreached" for
  // vertex 3.
  const std::vector<Edge<W>> edges{{0, 1, 1}, {1, 2, kInf - 1}, {2, 3, 1}};
  const auto g = CsrGraph<W>::from_edges(4, edges);
  REQUIRE_THROWS_AS(sssp::baseline::dijkstra_binary_heap(g, 0), std::overflow_error);
  const auto lh = sssp::paper::local_hierarchy(g);
  sssp::paper::SeededOrderedHierarchy<W> s{lh.hierarchy, {{0, W{0}}}, {{lh.native_entry[0], W{0}}}};
  CHECK_THROWS_AS(sssp::paper::evaluate(s), std::overflow_error);
}

TEST_CASE("20261127-evaluate-range-copies: least_value_per_vertex applies rule (a) of Q-83",
          "[regression][paper]") {
  // States 0, 1 project to vertex 0 and state 2 to vertex 1; vertex 2 has no copy.
  const std::vector<Vertex> pi{0, 0, 1};
  sssp::paper::EvalResult<W> r;
  r.value = {5, kInf, kInf};
  r.beyond_range = {0, 1, 0};
  SECTION("no offer beyond the range: vertices without a value are unreached") {
    std::vector<W> best;
    REQUIRE_NOTHROW(best = sssp::paper::least_value_per_vertex<W>(pi, r, 3));
    CHECK(best == std::vector<W>{5, kInf, kInf});
  }
  SECTION("an offer beyond the range: a vertex without a value throws") {
    r.range_exceeded = true;
    CHECK_THROWS_AS(sssp::paper::least_value_per_vertex<W>(pi, r, 3), std::overflow_error);
    CHECK_THROWS_AS(sssp::paper::least_value_per_vertex<W>(pi, r, 2), std::overflow_error);
    r.value[2] = 9;  // vertex 1 now has a value; the marked copy of vertex 0 is legal
    std::vector<W> best;
    REQUIRE_NOTHROW(best = sssp::paper::least_value_per_vertex<W>(pi, r, 2));
    CHECK(best == std::vector<W>{5, 9});
  }
  SECTION("malformed calls") {
    const std::vector<Vertex> short_pi{0};
    CHECK_THROWS_AS(sssp::paper::least_value_per_vertex<W>(short_pi, r, 3), std::invalid_argument);
    CHECK_THROWS_AS(sssp::paper::least_value_per_vertex<W>(pi, r, 1), std::out_of_range);
  }
}
