// Property test of Evaluate (Sec 4.3, Alg 2 / Alg 3, Lemma 4.6) on double lengths with full
// 53-bit mantissas, against an exact rational reference (task P3-EVAL-DOUBLE-ROUNDING).
//
// Inputs: random connected graphs (a random spanning tree plus extra edges, multi-edges
// allowed), n in [3, 40]. Every weight is M * 2^k with M uniform in [2^52, 2^53) (a full
// mantissa) and k uniform in [-92, -62], so w lies in [2^-40, 2^-9): weights of very different
// size share root paths of the Sec 4.2 link forest, which is where rounded root distances lose
// the low bits of small gaps (P4-REVIEW-hierarchy F-1, P4-REVIEW-local 4.2). Hierarchies: the
// Mode A Alg 4 base case (local_hierarchy, one state per vertex) and the threshold-SCC
// reference hierarchy (c0 = 1) on the arcs of both directions. One source, offer 0.
//
// Exact reference: every weight is an integer multiple of 2^-92, and so is every sum of them;
// sums stay below 40 * 2^-9 * 2^92 < 2^89, so a Dijkstra on unsigned __int128 multiples of
// 2^-92 gives the exact rational distances d*. Every value Evaluate can emit is at least the
// smallest weight 2^-40 (or 0 at the source), whose spacing 2^-92 makes it an exact multiple of
// 2^-92 too, so the comparison below is exact integer arithmetic.
//
// Tolerance (/correctness-review, Sec 3; docs/design/numerics.md): per vertex v,
//     |d(v) - d*(v)| <= k(v) * eps * d*(v),   eps = 2^-52,
// with k(v) the largest hop count over the shortest paths to v (exact ties included), and
// d(v) the least emission over the states of v. In addition no emission at any state x may lie
// below d*(pi(x)) by more than the same tolerance (Lemma 4.6: "every other output is at least
// delta"; an offer below delta is the failure mode of F-1). The test never widens this bound.
//
// Not covered here: the D-24 domain (no slot start reaches 2^52 nu: sums < 2^-3, units
// >= 2^-41) and overflow (all sums are far below DBL_MAX).

#include <algorithm>
#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <queue>
#include <random>
#include <utility>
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
using u128 = unsigned __int128;

constexpr int kScale = 92;  // every length is an integer multiple of 2^-kScale
constexpr u128 kNone = ~u128{0};

struct Instance {
  std::size_t n = 0;
  std::vector<Edge<double>> edges;
  std::vector<u128> scaled;  // edge weight * 2^kScale, exact
};

Instance random_instance(std::mt19937_64& rng) {
  Instance in;
  in.n = std::uniform_int_distribution<std::size_t>(3, 40)(rng);
  std::uniform_int_distribution<std::uint64_t> mant(std::uint64_t{1} << 52,
                                                    (std::uint64_t{1} << 53) - 1);
  std::uniform_int_distribution<int> expo(-92, -62);
  const auto add = [&](Vertex u, Vertex v) {
    const std::uint64_t m = mant(rng);
    const int k = expo(rng);
    const double w = std::ldexp(static_cast<double>(m), k);  // exact: m has 53 bits
    in.edges.push_back({u, v, w});
    in.scaled.push_back(u128{m} << (k + kScale));
  };
  for (Vertex v = 1; v < in.n; ++v) {
    add(std::uniform_int_distribution<Vertex>(0, v - 1)(rng), v);
  }
  const std::size_t extra = std::uniform_int_distribution<std::size_t>(0, in.n)(rng);
  for (std::size_t i = 0; i < extra; ++i) {
    std::uniform_int_distribution<Vertex> any(0, static_cast<Vertex>(in.n - 1));
    const Vertex u = any(rng);
    const Vertex v = any(rng);
    if (u != v) add(u, v);
  }
  return in;
}

struct Exact {
  std::vector<u128> dist;         // d* * 2^kScale
  std::vector<std::size_t> hops;  // largest hop count over the shortest paths
};

/// Exact Dijkstra on the scaled integers, then the largest hop count over the shortest-path
/// DAG (tight arcs, processed in order of distance; all lengths are positive).
Exact exact_distances(const Instance& in, Vertex s) {
  std::vector<std::vector<std::pair<Vertex, u128>>> adj(in.n);
  for (std::size_t i = 0; i < in.edges.size(); ++i) {
    adj[in.edges[i].u].emplace_back(in.edges[i].v, in.scaled[i]);
    adj[in.edges[i].v].emplace_back(in.edges[i].u, in.scaled[i]);
  }
  Exact ex;
  ex.dist.assign(in.n, kNone);
  using Item = std::pair<u128, Vertex>;
  std::priority_queue<Item, std::vector<Item>, std::greater<>> pq;
  ex.dist[s] = 0;
  pq.emplace(0, s);
  while (!pq.empty()) {
    const auto [d, u] = pq.top();
    pq.pop();
    if (d != ex.dist[u]) continue;
    for (const auto& [v, w] : adj[u]) {
      if (d + w < ex.dist[v]) {
        ex.dist[v] = d + w;
        pq.emplace(d + w, v);
      }
    }
  }
  std::vector<Vertex> order(in.n);
  for (Vertex v = 0; v < in.n; ++v) order[v] = v;
  std::sort(order.begin(), order.end(),
            [&](Vertex a, Vertex b) { return ex.dist[a] < ex.dist[b]; });
  ex.hops.assign(in.n, 0);
  for (const Vertex u : order) {
    for (const auto& [v, w] : adj[u]) {
      if (ex.dist[u] + w == ex.dist[v]) ex.hops[v] = std::max(ex.hops[v], ex.hops[u] + 1);
    }
  }
  return ex;
}

/// value * 2^kScale as an exact integer (value is a multiple of 2^-kScale, see file comment).
u128 scaled_of(double value) {
  const double t = std::ldexp(value, kScale);
  REQUIRE(t == std::floor(t));
  REQUIRE(t < std::ldexp(1.0, 127));
  return static_cast<u128>(t);
}

/// |got - want| <= k * eps * want with eps = 2^-52, in exact integers.
bool within(u128 got, u128 want, std::size_t k) {
  const u128 diff = got > want ? got - want : want - got;
  // diff * 2^52 <= k * want  <=>  diff <= floor(k * want / 2^52), diff being an integer;
  // k * want < 40 * 2^89 fits.
  return diff <= ((u128{k} * want) >> 52);
}

}  // namespace

namespace {

enum class Producer { kAlg4BaseCase, kReference };

struct Outcome {
  std::size_t runs = 0;
  std::size_t vertices = 0;
  double max_rel = 0;  // largest |d - d*| / d* seen (reported, not asserted)
};

void check(const Instance& in, Vertex s, Producer which, Outcome& out) {
  const auto g = CsrGraph<double>::from_edges(in.n, in.edges);
  sssp::paper::SeededOrderedHierarchy<double> seeded;
  if (which == Producer::kAlg4BaseCase) {
    const auto lh = sssp::paper::local_hierarchy(g);
    seeded = {lh.hierarchy, {{s, 0.0}}, {{lh.native_entry[s], 0.0}}};
  } else {
    sssp::paper::StateGraph<double> d;
    d.num_states = in.n;
    for (const auto& e : in.edges) {
      d.arcs.push_back({e.u, e.v, e.weight});
      d.arcs.push_back({e.v, e.u, e.weight});
    }
    std::vector<Vertex> pi(in.n);
    for (Vertex v = 0; v < in.n; ++v) pi[v] = v;
    auto h = sssp::paper::build_threshold_scc_hierarchy<double>(std::move(d), pi);
    seeded = {std::move(h), {{s, 0.0}}, {{static_cast<sssp::paper::StateId>(s), 0.0}}};
  }
  const auto valid = sssp::paper::validate_seeded_ordered_hierarchy(seeded, g);
  INFO(valid.summary());
  REQUIRE(valid.ok());
  const auto ex = exact_distances(in, s);
  const auto r = sssp::paper::evaluate(seeded);
  const auto& pi = seeded.hierarchy.projection;
  std::vector<u128> best(in.n, kNone);
  for (const auto& [x, value] : r.emissions) {
    const Vertex v = pi[x];
    const u128 got = scaled_of(value);
    INFO("state " << x << " of vertex " << v << " emits " << value);
    // Lemma 4.6: no output below delta (beyond the rounding tolerance).
    CHECK((got >= ex.dist[v] || within(got, ex.dist[v], ex.hops[v])));
    best[v] = std::min(best[v], got);
  }
  for (Vertex v = 0; v < in.n; ++v) {
    INFO("vertex " << v << " hops " << ex.hops[v]);
    REQUIRE(best[v] != kNone);  // connected: every vertex has an emitted copy
    CHECK(within(best[v], ex.dist[v], ex.hops[v]));
    if (ex.dist[v] != 0) {
      const u128 diff = best[v] > ex.dist[v] ? best[v] - ex.dist[v] : ex.dist[v] - best[v];
      out.max_rel =
          std::max(out.max_rel, static_cast<double>(diff) / static_cast<double>(ex.dist[v]));
    }
  }
  ++out.runs;
  out.vertices += in.n;
}

}  // namespace

TEST_CASE("Evaluate on full-mantissa doubles is within k eps of the exact distances",
          "[property][paper][evaluate]") {
  Outcome out;
  for (std::uint64_t seed = 1; seed <= 300; ++seed) {
    std::mt19937_64 rng(seed);
    const Instance in = random_instance(rng);
    const Vertex s = std::uniform_int_distribution<Vertex>(0, static_cast<Vertex>(in.n - 1))(rng);
    INFO("seed " << seed << " n " << in.n << " m " << in.edges.size() << " source " << s);
    check(in, s, Producer::kAlg4BaseCase, out);
    check(in, s, Producer::kReference, out);
  }
  WARN("runs " << out.runs << " vertices " << out.vertices << " max relative error "
               << out.max_rel);
  CHECK(out.runs == 600);
}
