// Pinned behaviour, review P4-REVIEW F-2 (docs/reviews/P4-REVIEW-owner-model.md), lead decision
// Q-81. Not a bug: this file fixes the behaviour so that a later change cannot alter it silently.
//
// Sec 6.2 (arXiv 2611.34911v1, l.1495-1500): the pruned multi-center search of Estimate relaxes
// d + w along edges of the sample S. For uint64 weights d + w is a real path length in the graph
// handed to Estimate, i.e. a tentative path length, so the overflow rule (correctness-review 2a)
// allows std::overflow_error when it reaches the sentinel 2^64 - 1, exactly as in the base-case
// Dijkstra (WeightTraits<uint64_t>::checked_add). Q-81: keep this behaviour.
//
// Input (review E9): complete graph on t = 70 pivots, weight base + (x mod 1000) with x from the
// xorshift64 (13, 7, 17) sequence seeded with 99, WordRng(3), Mode A parameters.
//   base = 2^63: the first center's search settles a neighbour at d >= 2^63 and relaxes an edge
//                of weight >= 2^63, so d + w >= 2^64: std::overflow_error.
//   base = 2^62: every relaxed sum is below 2^63 + 2^62 + 2000 < 2^64 and the run succeeds; the
//                output satisfies Lemma 6.7(1) against Floyd-Warshall.

#include <catch2/catch_test_macros.hpp>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

#include "paper/model/random.hpp"
#include "paper/pivots/estimate.hpp"
#include "sssp/graph.hpp"
#include "support/floyd_warshall.hpp"

using sssp::Edge;
using sssp::Vertex;
using sssp::paper::model::WordRng;
using sssp::paper::pivots::check_estimate;
using sssp::paper::pivots::Demand;
using sssp::paper::pivots::estimate;

namespace {

using W = std::uint64_t;
constexpr std::size_t kT = 70;

std::vector<Edge<W>> sample_with_base(W base) {
  std::uint64_t x = 99;
  std::vector<Edge<W>> s;
  for (Vertex u = 0; u < kT; ++u) {
    for (Vertex v = u + 1; v < kT; ++v) {
      x ^= x << 13U;
      x ^= x >> 7U;
      x ^= x << 17U;
      s.push_back({u, v, base + (x % 1000)});
    }
  }
  return s;
}

std::vector<Demand> all_pairs() {
  std::vector<Demand> q;
  for (Vertex x = 0; x < kT; ++x) {
    for (Vertex y = x + 1; y < kT; ++y) q.push_back({x, y});
  }
  return q;
}

}  // namespace

TEST_CASE("Q-81: uint64 Estimate throws when a sample path d + w reaches 2^64",
          "[regression][estimate]") {
  const auto s = sample_with_base(W{1} << 63U);
  const auto q = all_pairs();
  WordRng rng(3);
  CHECK_THROWS_AS(estimate<W>(kT, s, q, rng), std::overflow_error);
}

TEST_CASE("Q-81: the same uint64 instance with base 2^62 succeeds and bounds every pair",
          "[regression][estimate]") {
  const auto s = sample_with_base(W{1} << 62U);
  const auto q = all_pairs();
  const auto dist = sssp::test::floyd_warshall<W>(kT, s);
  WordRng rng(3);
  const auto r = estimate<W>(kT, s, q, rng);
  CHECK(check_estimate<W>(kT, s, q, r, dist).empty());
}
