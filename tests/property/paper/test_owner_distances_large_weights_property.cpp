// Property test for Sec 7.4 / Algorithm 7 (OwnerDistances) of arXiv 2611.34911v1 on inputs with
// large weights (2^52 .. 2^63) and the overflow rule (include/sssp/paper.hpp; regression
// 20261127-calendar-scale-overflow, review F-1).
//
// Inputs: seeded random trees of spokes in [2^52, 2^53) plus chords whose weights are
// log-uniform in [2^52, 2^63), separator sizes b in {1, 2, 3, 4, n}, exact route names with
// P = 1 (Definition 6.1). Every weight is a multiple of 2^40, so the double instance (the same
// integers times 2^960, i.e. lengths in [2^1012, 2^1023)) is dyadic and its Sec 7 sums are
// exact (Q-06, Q-55 option A).
//
// Checked statements, against an exact O(n^2) Dijkstra on G' in unsigned __int128 written here:
//   * D-36: every successfully built uint64 AuxGraph is accepted by Alg 7, including both
//     sides of the former 64-bit calendar range; J and 2^7 J equal the independent oracle;
//   * double retains the sufficient range and explicit calendar-overflow rejections outside
//     it. Every returned distance is exact; preprocessing rejections are counted separately.

#include <algorithm>
#include <catch2/catch_template_test_macros.hpp>
#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

#include "paper/local/owner_decomposition.hpp"
#include "paper/owner/aux_metric.hpp"
#include "paper/owner/calendars.hpp"
#include "paper/owner/owner_distances.hpp"
#include "paper/pivots/name_routes.hpp"
#include "sssp/graph.hpp"
#include "sssp/result.hpp"
#include "support/prng.hpp"

namespace {

using sssp::CsrGraph;
using sssp::Edge;
using sssp::Vertex;
using sssp::paper::owner::AuxGraph;
using sssp::paper::pivots::PivotRoutingInstance;
using sssp::paper::pivots::RouteNames;
namespace ow = sssp::paper::owner;

using Exact = unsigned __int128;
constexpr Exact kInfExact = ~Exact{0};
constexpr unsigned kLowZeroBits = 40;      // every raw weight is a multiple of 2^40
constexpr int kDoubleShift = 960;          // double length = raw weight * 2^960
constexpr int kDoubleUnitLog2 = 40 + 960;  // exact images count units of 2^1000

/// The raw integer weight as a length of type W.
template <class W>
W to_length(std::uint64_t raw) {
  if constexpr (std::is_floating_point_v<W>) {
    return std::ldexp(static_cast<double>(raw), kDoubleShift);  // exact: raw has <= 24 bits set
  } else {
    return raw;
  }
}

/// Exact integer image of a length (uint64 as is; double in units of 2^1000).
template <class W>
Exact image(W x) {
  if constexpr (std::is_floating_point_v<W>) {
    const double y = std::ldexp(x, -kDoubleUnitLog2);
    REQUIRE(y == std::floor(y));
    return static_cast<Exact>(y);
  } else {
    return static_cast<Exact>(x);
  }
}

/// Whether 2^k x does not fit W (integers: reaches the sentinel; double: not finite).
template <class W>
bool scaled_too_big(Exact x_image, unsigned k) {
  if constexpr (std::is_floating_point_v<W>) {
    // x 2^k is finite iff x_image 2^(1000 + k) < 2^1024 (x_image < 2^24 here).
    return (x_image << k) >= (Exact{1} << (1024 - kDoubleUnitLog2));
  } else {
    return (x_image << k) >= static_cast<Exact>(sssp::WeightTraits<W>::infinity());
  }
}

/// A path-like random tree of spokes in [2^52, 2^53) (each vertex hangs below its predecessor
/// with probability 3/4, so tree paths are long) plus chords of three kinds:
///   * log-uniform in [2^52, 2^63);
///   * long-range: between 1/2 and 1 times the tree distance D of the ends, so that the chord
///     stays in the reduced graph of Sec 5.1 (w <= D_T, l.965-966);
///   * a pair as in the regression case: a shortcut between the parents of the ends of weight
///     D/4 .. D/2 and a chord of 9D/10 .. D between the ends. The shortcut keeps the pivot
///     distance d_GP small, so the chord is radial (2 d_e <= w) with w' = w + d_e, and for a long
///     D its 2^7 w' does not fit 64 bits while every R stays small.
std::vector<Edge<std::uint64_t>> raw_edges(std::size_t n, sssp::test::SplitMix64& rng) {
  const auto round = [](std::uint64_t w) { return (w >> kLowZeroBits) << kLowZeroBits; };
  std::vector<Edge<std::uint64_t>> e;
  std::vector<Vertex> parent(n, sssp::kNoVertex);
  std::vector<std::uint64_t> up(n, 0);  // weight of the edge to the parent
  for (Vertex v = 1; v < n; ++v) {
    const std::uint64_t w = round((std::uint64_t{1} << 52) + rng.below(std::uint64_t{1} << 52));
    parent[v] = rng.below(4) == 0 ? static_cast<Vertex>(rng.below(v)) : v - 1;
    up[v] = w;
    e.push_back({parent[v], v, w});
  }
  const auto tree_distance = [&](Vertex x, Vertex y) {
    std::vector<Exact> from_x(n, kInfExact);
    Exact s = 0;
    for (Vertex v = x; v != sssp::kNoVertex; v = parent[v]) {
      from_x[v] = s;
      s += up[v];
    }
    Exact t = 0;
    for (Vertex v = y;; v = parent[v]) {
      if (from_x[v] != kInfExact) return from_x[v] + t;
      t += up[v];
    }
  };
  const auto between = [&](Exact lo, Exact hi) {
    return static_cast<std::uint64_t>(lo + rng.below(static_cast<std::uint64_t>(hi - lo) + 1));
  };
  const auto heavy = [&](std::uint64_t w) {
    return round(std::max(w, (std::uint64_t{1} << 53) + (std::uint64_t{1} << kLowZeroBits)));
  };
  const std::size_t chords = rng.between(1, n / 2);
  for (std::size_t i = 0; i < chords; ++i) {
    const std::uint64_t kind = rng.below(3);
    // A pair joins the first and the last quarter of the vertex order (far apart on the path).
    const auto u = static_cast<Vertex>(kind == 2 ? rng.below(n / 4) : rng.below(n));
    const auto v = static_cast<Vertex>(kind == 2 ? n - 1 - rng.below(n / 4) : rng.below(n));
    if (u == v) continue;
    const Exact d = tree_distance(u, v);
    switch (kind) {
      case 0: {
        const auto ex = static_cast<unsigned>(rng.between(52, 62));
        e.push_back({u, v, round((std::uint64_t{1} << ex) + rng.below(std::uint64_t{1} << ex))});
        break;
      }
      case 1:
        e.push_back({u, v, heavy(between(d / 2, d))});
        break;
      default: {
        const Vertex x = parent[u] == sssp::kNoVertex ? u : parent[u];
        const Vertex y = parent[v] == sssp::kNoVertex ? v : parent[v];
        if (x != y) e.push_back({x, y, heavy(between(d / 4, d / 2))});
        e.push_back({u, v, heavy(between(d * 9 / 10, d))});
        break;
      }
    }
  }
  return e;
}

/// Least instance weight >= d_GP on every edge (P = 1, Definition 6.1); exact Floyd-Warshall.
template <class W>
RouteNames<W> exact_names(const PivotRoutingInstance<W>& inst) {
  const std::size_t t = inst.t;
  std::vector<std::vector<Exact>> d(t, std::vector<Exact>(t, kInfExact));
  for (std::size_t i = 0; i < t; ++i) d[i][i] = 0;
  for (const auto& e : inst.edges) {
    const Exact w = image(e.weight);
    d[e.u][e.v] = std::min(d[e.u][e.v], w);
    d[e.v][e.u] = std::min(d[e.v][e.u], w);
  }
  for (std::size_t k = 0; k < t; ++k) {
    for (std::size_t i = 0; i < t; ++i) {
      if (d[i][k] == kInfExact) continue;
      for (std::size_t j = 0; j < t; ++j) {
        if (d[k][j] != kInfExact) d[i][j] = std::min(d[i][j], d[i][k] + d[k][j]);
      }
    }
  }
  std::vector<W> weights;
  for (const auto& e : inst.edges) weights.push_back(e.weight);
  std::ranges::sort(weights);
  std::vector<W> chosen;
  for (const auto& e : inst.edges) {
    W best = e.weight;
    for (const W a : weights) {
      if (a > e.weight) break;
      if (image(a) >= d[e.u][e.v]) {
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

/// O(n^2) Dijkstra on G' from the root a, exact (independent of src/).
template <class W>
std::vector<Exact> exact_j(const AuxGraph<W>& aux) {
  const std::size_t n = aux.num_vertices();
  std::vector<Exact> d(n, kInfExact);
  std::vector<std::uint8_t> done(n, 0);
  d[ow::kAuxRoot] = 0;
  for (std::size_t it = 0; it < n; ++it) {
    std::size_t u = n;
    for (std::size_t v = 0; v < n; ++v) {
      if (done[v] == 0 && d[v] != kInfExact && (u == n || d[v] < d[u])) u = v;
    }
    if (u == n) break;
    done[u] = 1;
    for (const auto& arc : aux.graph.arcs(static_cast<Vertex>(u))) {
      const Exact c = d[u] + image(arc.weight);
      if (c < d[arc.to]) d[arc.to] = c;
    }
  }
  return d;
}

struct Tally {
  std::size_t instances = 0;
  std::size_t construction_rejected = 0;  // Sec 5-6 pipeline overflow before Alg 7 (D-20: A_e)
  std::size_t inside = 0;                 // 2^8 max R fits W
  std::size_t inside_with_unscalable_edge = 0;
  std::size_t inside_with_saturated_grid = 0;
  std::size_t outside_thrown = 0;
  std::size_t outside_returned = 0;
};

template <class W>
void check_one(const std::vector<Edge<std::uint64_t>>& raw, std::size_t n, std::size_t b,
               Tally& tally) {
  ++tally.instances;
  std::vector<Edge<W>> edges;
  for (const auto& e : raw) edges.push_back({e.u, e.v, to_length<W>(e.weight)});
  const auto g = CsrGraph<W>::from_edges(n, edges);
  AuxGraph<W> aux;
  try {
    const auto od = sssp::paper::owner_decomposition(g, b);
    const auto pe = ow::projected_interowner_edges(g, od);
    const auto cls = ow::classify_outer_edges(g, od, pe, exact_names(pe.instance));
    aux = ow::build_aux_graph(g, od, cls);
  } catch (const std::overflow_error&) {
    ++tally.construction_rejected;  // outside Sec 7; documented by D-20 (A_e) and D-29
    return;
  }
  Exact max_r = 0;
  for (const W r : aux.owner_distance) max_r = std::max(max_r, image(r));
  bool unscalable_edge = false;
  for (const auto& e : aux.graph.edges()) {
    if (scaled_too_big<W>(image(e.weight), ow::kCalendarScaleLog2)) unscalable_edge = true;
  }
  // The range of Sec 7 (D-20 as revised by this task): 2^7 r, 2^7 R and U+ (<= 2^8 R) must fit;
  // every other scaled quantity saturates. Sufficient: 2^8 max R fits.
  const bool inside = !scaled_too_big<W>(max_r, ow::kCalendarScaleLog2 + 1);
  const auto want = exact_j(aux);

  bool error = false;
  std::string message;
  ow::OwnerDistancesResult<W> res;
  try {
    res = ow::owner_distances(aux);
  } catch (const std::overflow_error& ex) {  // any other exception fails the test case
    error = true;
    message = ex.what();
  }
  INFO("owner_distances: " << (error ? message : std::string("returned")));
  if constexpr (!std::is_floating_point_v<W>) {
    REQUIRE(!error);  // D-36: no legacy 64-bit calendar rejection is permitted for valid G'.
  }
  if (inside) {
    ++tally.inside;
    if (unscalable_edge) ++tally.inside_with_unscalable_edge;
    if (scaled_too_big<W>(max_r, ow::kCalendarScaleLog2 + ow::kGridOctavesAbove)) {
      ++tally.inside_with_saturated_grid;  // the top grid point 2^9 max R does not fit
    }
    REQUIRE(!error);  // the overflow rule: no auxiliary quantity raises inside the range
  } else if (error) {
    ++tally.outside_thrown;
    // Outside the range only 2^7 R or U+ can be the cause, both <= 2^8 max R; whether U+ fits
    // depends on the grid origin, so a run there may also return (checked exactly below).
    REQUIRE(scaled_too_big<W>(max_r, ow::kCalendarScaleLog2 + 1));
    REQUIRE(message.rfind("calendars:", 0) == 0);
    return;
  } else {
    ++tally.outside_returned;
  }
  REQUIRE(res.distance.size() == aux.num_vertices());
  for (Vertex v = 0; v < aux.num_vertices(); ++v) {
    INFO("aux vertex " << v);
    REQUIRE(image(res.distance[v]) == want[v]);
    REQUIRE(image(res.scaled_distance[v]) == (want[v] << ow::kCalendarScaleLog2));
  }
}

}  // namespace

TEMPLATE_TEST_CASE("Alg 7: exact J and no stray overflow with weights 2^52 .. 2^63",
                   "[property][paper][owner]", std::uint64_t, double) {
  using W = TestType;
  Tally tally;
  for (std::uint64_t seed = 1; seed <= 320; ++seed) {
    sssp::test::SplitMix64 rng(seed * 0x9E3779B97F4A7C15ULL);
    const std::size_t n = rng.between(12, 40);
    const auto raw = raw_edges(n, rng);
    for (const std::size_t b :
         {std::size_t{1}, std::size_t{2}, std::size_t{3}, std::size_t{4}, n}) {
      INFO("seed " << seed << " n " << n << " b " << b);
      check_one<W>(raw, n, b, tally);
    }
  }
  INFO("instances " << tally.instances << " rejected " << tally.construction_rejected << " inside "
                    << tally.inside << " inside+unscalable " << tally.inside_with_unscalable_edge
                    << " inside+saturated grid " << tally.inside_with_saturated_grid
                    << " outside thrown " << tally.outside_thrown << " outside returned "
                    << tally.outside_returned);
  // Coverage: the generator reaches both sides of the range, the unscalable edges and the
  // saturated grid tops inside it.
  CHECK(tally.inside >= 100);
  CHECK(tally.inside_with_unscalable_edge >= 30);
  CHECK(tally.inside_with_saturated_grid >= 10);
  if constexpr (std::is_floating_point_v<W>) {
    CHECK(tally.outside_thrown >= 10);
  } else {
    CHECK(tally.outside_thrown == 0);
    CHECK(tally.outside_returned >= 10);
    CHECK(tally.inside + tally.outside_returned + tally.construction_rejected == tally.instances);
  }
}
