// Regression 20261127-calendar-scale-overflow
// (record: cases/20261127-calendar-scale-overflow.json; review report
// docs/reviews/P4-REVIEW-owner-model.md, F-1).
//
// Input (uint64, K + 3 vertices, K + 4 edges, separator size b = 2, exact route names with
// P = 1, which satisfy Definition 6.1; no randomness): the path 0 - 1 - ... - K of K edges of
// weight 2^53, the edge 0 - K of weight K 2^52, the edges 0 - (K + 1) and K - (K + 2) of weight 1
// and the edge (K + 1) - (K + 2) of weight K 2^53. The review reported K = 11 (14 vertices,
// 15 edges).
//
// In G' the edge (K + 1) - (K + 2) is a radial chord with w' = w + d_e of about 2^57.04 for
// K = 11. Its 2^7 multiple, formed by the 2^7 scaling of Alg 7 (Lemma 7.3 l.1723-1724, D-21),
// does not fit 64 bits, and owner_distances threw
// std::overflow_error("calendars: 2^7 x does not fit the weight type") in its edge scan
// (Alg 7 l.6) for K = 11 and K = 12; K = 10 (2^7 w' still fits) was accepted.
//
// Expected: max R = 2^53, so 2^10 max R < 2^64 and the input is inside the range of D-20. The
// chord has w' > R at both ends, so no offer over it survives (Sec 7.4 l.1821-1823); its scaled
// length is an auxiliary quantity and must not raise (overflow rule, include/sssp/paper.hpp).
// owner_distances returns J = d_{w'}(v, a) for every vertex of G'. The expected J is taken from
// two oracles that share no code with src/paper: an O(n^2) Dijkstra on G' in unsigned __int128
// written below, and the baseline Bellman-Ford (src/baseline) on G'.
//
// The double instance repeats the shape near the top of the double range (every weight times
// 2^960, the unit edges 2^980 so that every sum stays exact): 2^10 max R is finite, 2^7 w' of
// the chord is not.

#include <algorithm>
#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <type_traits>
#include <vector>

#include "paper/local/owner_decomposition.hpp"
#include "paper/owner/aux_metric.hpp"
#include "paper/owner/owner_distances.hpp"
#include "paper/pivots/name_routes.hpp"
#include "sssp/baseline.hpp"
#include "sssp/graph.hpp"
#include "sssp/result.hpp"
#include "support/floyd_warshall.hpp"

namespace {

using sssp::CsrGraph;
using sssp::Edge;
using sssp::Vertex;
using sssp::paper::owner::AuxGraph;
using sssp::paper::pivots::PivotRoutingInstance;
using sssp::paper::pivots::RouteNames;
namespace ow = sssp::paper::owner;

using Exact = unsigned __int128;

/// Exact integer image of a length in units of `unit` (1 for uint64, 2^980 for double).
template <class W>
Exact image(W x, W unit) {
  if constexpr (std::is_floating_point_v<W>) {
    const W y = x / unit;  // exact: unit is a power of two and x a multiple of it
    REQUIRE(y == std::floor(y));
    REQUIRE(y < W{0x1p100});
    return static_cast<Exact>(y);
  } else {
    return static_cast<Exact>(x / unit);
  }
}

/// Least instance weight >= d_GP on every edge (P = 1, Definition 6.1), by Floyd-Warshall.
template <class W>
RouteNames<W> exact_names(const PivotRoutingInstance<W>& inst) {
  const auto dist = sssp::test::floyd_warshall<W>(inst.t, inst.edges);
  std::vector<W> weights;
  for (const auto& e : inst.edges) weights.push_back(e.weight);
  std::ranges::sort(weights);
  std::vector<W> chosen;
  for (const auto& e : inst.edges) {
    W best = e.weight;
    for (const W a : weights) {
      if (a > e.weight) break;
      if (a >= dist[e.u][e.v]) {
        best = a;
        break;
      }
    }
    chosen.push_back(best);
  }
  RouteNames<W> names;
  names.p_log2 = 0;
  names.dictionary = chosen;
  std::ranges::sort(names.dictionary);
  names.dictionary.erase(std::unique(names.dictionary.begin(), names.dictionary.end()),
                         names.dictionary.end());
  for (const W c : chosen) {
    const auto it = std::ranges::lower_bound(names.dictionary, c);
    names.name.push_back(static_cast<std::uint32_t>(it - names.dictionary.begin()));
  }
  return names;
}

/// The review's family: big = 2^53 (uint64) or 2^1013 (double), unit edges of weight `small`.
template <class W>
std::vector<Edge<W>> chord_family(Vertex k, W big, W small) {
  std::vector<Edge<W>> e;
  for (Vertex v = 0; v < k; ++v) e.push_back({v, v + 1, big});
  W half_k{0};  // k 2^52 = k big / 2, by additions
  for (Vertex i = 0; i < k; ++i) half_k += big / W{2};
  W full_k{0};
  for (Vertex i = 0; i < k; ++i) full_k += big;
  e.push_back({0, k, half_k});
  e.push_back({0, k + 1, small});
  e.push_back({k, k + 2, small});
  e.push_back({k + 1, k + 2, full_k});
  return e;
}

template <class W>
AuxGraph<W> make_aux(const std::vector<Edge<W>>& edges, std::size_t n, std::size_t b = 2) {
  const auto g = CsrGraph<W>::from_edges(n, edges);
  const auto od = sssp::paper::owner_decomposition(g, b);
  const auto pe = ow::projected_interowner_edges(g, od);
  const auto cls = ow::classify_outer_edges(g, od, pe, exact_names(pe.instance));
  return ow::build_aux_graph(g, od, cls);
}

/// O(n^2) Dijkstra on G' from the root a, exact (independent of src/).
template <class W>
std::vector<Exact> exact_j(const AuxGraph<W>& aux, W unit) {
  const std::size_t n = aux.num_vertices();
  constexpr Exact kInf = ~Exact{0};
  std::vector<Exact> d(n, kInf);
  std::vector<std::uint8_t> done(n, 0);
  d[ow::kAuxRoot] = 0;
  for (std::size_t it = 0; it < n; ++it) {
    std::size_t u = n;
    for (std::size_t v = 0; v < n; ++v) {
      if (done[v] == 0 && d[v] != kInf && (u == n || d[v] < d[u])) u = v;
    }
    if (u == n) break;
    done[u] = 1;
    for (const auto& arc : aux.graph.arcs(static_cast<Vertex>(u))) {
      const Exact c = d[u] + image(arc.weight, unit);
      if (c < d[arc.to]) d[arc.to] = c;
    }
  }
  return d;
}

/// The premises of the case: inside D-20 (2^10 max R fits W) and an edge whose 2^7 w' does not.
template <class W>
bool scaled_edge_overflows(const AuxGraph<W>& aux) {
  W max_r{0};
  for (const W r : aux.owner_distance) max_r = std::max(max_r, r);
  W max_w{0};
  for (const auto& e : aux.graph.edges()) max_w = std::max(max_w, e.weight);
  if constexpr (std::is_floating_point_v<W>) {
    REQUIRE(std::isfinite(std::ldexp(max_r, 10)));
    return !std::isfinite(std::ldexp(max_w, 7));
  } else {
    REQUIRE(static_cast<Exact>(max_r) << 10 < static_cast<Exact>(~W{0}));
    return (static_cast<Exact>(max_w) << 7) >= static_cast<Exact>(~W{0});
  }
}

template <class W>
void check_family(Vertex k, W big, W small, W unit, bool expect_overflowing_edge) {
  INFO("K = " << k);
  const auto aux = make_aux(chord_family(k, big, small), k + 3);
  REQUIRE(scaled_edge_overflows(aux) == expect_overflowing_edge);
  const auto want = exact_j(aux, unit);
  // Second oracle: the baseline Bellman-Ford on G' (every d[u] + w' fits W here).
  const auto bf = sssp::baseline::bellman_ford(aux.graph, ow::kAuxRoot);
  for (Vertex v = 0; v < aux.num_vertices(); ++v) REQUIRE(image(bf.dist[v], unit) == want[v]);

  sssp::Diagnostics diag;
  ow::OwnerDistancesResult<W> res;
  REQUIRE_NOTHROW(res = ow::owner_distances(aux, &diag));
  REQUIRE(res.distance.size() == aux.num_vertices());
  for (Vertex v = 0; v < aux.num_vertices(); ++v) {
    INFO("aux vertex " << v);
    CHECK(image(res.distance[v], unit) == want[v]);
  }
}

}  // namespace

TEST_CASE("20261127-calendar-scale-overflow: every distance of the input fits",
          "[regression][paper][owner]") {
  // The premise: expected_dist of the record (source 0, K = 11), from exact_sssp.py.
  using W = std::uint64_t;
  constexpr W kBig = W{1} << 53;
  const auto g = CsrGraph<W>::from_edges(14, chord_family<W>(11, kBig, 1));
  std::vector<W> expected;
  for (W i = 0; i <= 8; ++i) expected.push_back(i * kBig);
  for (W i = 15; i >= 11; i -= 2) expected.push_back(i * (kBig / 2));
  expected.push_back(1);
  expected.push_back(11 * (kBig / 2) + 1);
  const auto r = sssp::baseline::dijkstra_binary_heap(g, 0);
  CHECK(r.dist == expected);
}

TEST_CASE("20261127-calendar-scale-overflow: uint64 radial chord with 2^7 w' >= 2^64",
          "[regression][paper][owner]") {
  using W = std::uint64_t;
  constexpr W kBig = W{1} << 53;
  // K = 10: 2^7 w' still fits (accepted before the fix); K = 11 (the review's case) and K = 12:
  // it does not.
  check_family<W>(10, kBig, 1, 1, false);
  check_family<W>(11, kBig, 1, 1, true);
  check_family<W>(12, kBig, 1, 1, true);
}

TEST_CASE("20261127-calendar-scale-overflow: double radial chord with 2^7 w' beyond DBL_MAX",
          "[regression][paper][owner]") {
  const double big = std::ldexp(1.0, 1013);
  const double small = std::ldexp(1.0, 980);
  check_family<double>(10, big, small, small, false);
  check_family<double>(11, big, small, small, true);
  check_family<double>(12, big, small, small, true);
}

// Same root (reported by the outer-construction owner; tests/differential/paper_experimental/
// test_outer_forced_vs_dijkstra.cpp, "D-20 versus the overflow rule"): one edge 0 - 1 of weight
// R, b = 3, so vertex 1 hangs below the single pivot with r = R. build_calendars threw
// "calendars: 2^9 max R does not fit" for R = 2^55, where d(0, 1) = 2^55 and the largest
// d[u] + w is 2^56. The top of the grid (the first point >= 4 max R, scaled 2^9 max R, Q-56) is
// only compared with finite scaled lengths, so it may saturate; the upper marker U+ = 2^8 R (a
// marker value) still fits. Expected: J = (0, R), derived from the input.
TEST_CASE("20261127-calendar-scale-overflow: one edge with 2^9 R beyond the type",
          "[regression][paper][owner]") {
  SECTION("uint64: R = 2^55 and 3 2^54 (2^8 R fits, 2^9 R does not)") {
    using W = std::uint64_t;
    for (const W r : {W{1} << 55, W{3} << 54}) {
      INFO("R = " << r);
      const auto aux = make_aux<W>({{0, 1, r}}, 2, 3);
      REQUIRE(aux.num_vertices() == 2);
      REQUIRE(aux.owner_distance[1] == r);
      ow::OwnerDistancesResult<W> res;
      REQUIRE_NOTHROW(res = ow::owner_distances(aux));
      CHECK(res.distance == std::vector<W>{0, r});
    }
  }
  SECTION("double: R = 2^1015 and 1.5 2^1015 (2^8 R finite, 2^9 R not)") {
    using W = double;
    for (const W r : {std::ldexp(1.0, 1015), std::ldexp(1.5, 1015)}) {
      INFO("R = " << r);
      const auto aux = make_aux<W>({{0, 1, r}}, 2, 3);
      REQUIRE(aux.num_vertices() == 2);
      REQUIRE(aux.owner_distance[1] == r);
      ow::OwnerDistancesResult<W> res;
      REQUIRE_NOTHROW(res = ow::owner_distances(aux));
      CHECK(res.distance == std::vector<W>{0, r});
    }
  }
}
