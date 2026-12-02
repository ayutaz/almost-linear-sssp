// Independent review of the complete outer construction (arXiv 2611.34911v1,
// Sec. 8.2-8.3, Alg. 8 l.8-17).  The graph generator and Dijkstra oracle here are
// intentionally self-contained; this test does not use the repository generators
// or baseline solvers as an oracle.

#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <limits>
#include <queue>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

#include "experimental/paper_experimental/sssp.hpp"
#include "experimental/paper_experimental/thresholds.hpp"
#include "sssp/graph.hpp"
#include "sssp/result.hpp"
#include "sssp/verify.hpp"

namespace {

using sssp::CsrGraph;
using sssp::Edge;
using sssp::SsspResult;
using sssp::Vertex;
namespace pe = sssp::paper_experimental;

__extension__ typedef unsigned __int128 Wide;

// Four-vertex light clusters joined by a very heavy bridge reproduce the scale
// separation used by the paper's outer and local constructions.  The graph is
// deterministic, so every failure is reproducible without a hidden generator.
template <class W>
CsrGraph<W> clustered_graph(std::size_t clusters, std::size_t last_cluster_size = 40) {
  constexpr std::size_t kCluster = 40;
  std::vector<Edge<W>> edges;
  edges.reserve((clusters * kCluster + last_cluster_size) * 2);
  std::size_t first = 0;
  for (std::size_t c = 0; c < clusters; ++c) {
    const std::size_t size = c + 1 == clusters ? last_cluster_size : kCluster;
    for (std::size_t i = 1; i < size; ++i) {
      edges.push_back({static_cast<Vertex>(first + i - 1), static_cast<Vertex>(first + i),
                       static_cast<W>(1 + (i % 4))});
    }
    for (std::size_t i = 0; i + 2 < size; i += 2) {
      edges.push_back({static_cast<Vertex>(first + i), static_cast<Vertex>(first + i + 2),
                       static_cast<W>(1 + (i % 3))});
    }
    if (c != 0) {
      edges.push_back({static_cast<Vertex>(first - 1), static_cast<Vertex>(first),
                       static_cast<W>(std::uint64_t{1} << 20)});
    }
    first += size;
  }
  return CsrGraph<W>::from_edges(first, std::move(edges));
}

// A direct binary-heap Dijkstra implementation is the independent distance
// oracle.  The reviewed instances are far below the physical sentinel, but the
// wide sum keeps the oracle honest if a future case raises an edge weight.
template <class W>
std::vector<W> independent_dijkstra(const CsrGraph<W>& g, Vertex source) {
  const W inf = sssp::WeightTraits<W>::infinity();
  std::vector<W> dist(g.num_vertices(), inf);
  using Item = std::pair<W, Vertex>;
  std::priority_queue<Item, std::vector<Item>, std::greater<>> queue;
  dist[source] = W{0};
  queue.emplace(W{0}, source);
  while (!queue.empty()) {
    const auto [du, u] = queue.top();
    queue.pop();
    if (du != dist[u]) continue;
    for (const auto& arc : g.arcs(u)) {
      W candidate{};
      if constexpr (std::is_same_v<W, std::uint64_t>) {
        const Wide sum = static_cast<Wide>(du) + arc.weight;
        if (sum >= static_cast<Wide>(inf)) continue;
        candidate = static_cast<W>(sum);
      } else {
        candidate = du + arc.weight;
        if (!std::isfinite(candidate)) continue;
      }
      if (candidate < dist[arc.to]) {
        dist[arc.to] = candidate;
        queue.emplace(candidate, arc.to);
      }
    }
  }
  return dist;
}

std::uint64_t counter(const sssp::Diagnostics& diag, const std::string& key) {
  const auto it = diag.counters.find(key);
  return it == diag.counters.end() ? 0 : it->second;
}

template <class W>
void review_setting(const pe::ThresholdSetting& setting, const CsrGraph<W>& graph, Vertex source,
                    std::uint64_t seed) {
  INFO("setting=" << setting.name << " n=" << graph.num_vertices() << " source=" << source
                  << " seed=" << seed);
  REQUIRE(setting.params.outer_applies(graph.num_vertices()));
  const auto expected = independent_dijkstra(graph, source);
  SsspResult<W> result;
  REQUIRE_NOTHROW(result = pe::paper_sssp(graph, source, setting.params, seed));

  // Alg. 8 l.15-17: exact distances and a restored predecessor tree on the
  // original graph.  Integral-valued doubles are dyadic and exact here.
  REQUIRE(result.dist == expected);
  const auto certificate =
      sssp::verify_sssp(graph, source, result, &expected, sssp::Tolerance::for_graph(graph));
  INFO(certificate.summary());
  REQUIRE(certificate.ok);

  // The construction branch and every Alg. 4 atom call must be observable.
  CHECK(counter(result.diag, "mode_b.branch.outer_construction") == 1);
  CHECK(counter(result.diag, "mode_b.branch.outer_base_case") == 0);
  const auto calls = counter(result.diag, "mode_b.local.calls");
  const auto radial = counter(result.diag, "mode_b.local.radial");
  const auto base = counter(result.diag, "mode_b.local.base_case");
  REQUIRE(calls > 0);
  CHECK(radial + base == calls);
  CHECK(base == result.diag.fallbacks.size());
  const std::string local_reason =
      sssp::paper::local_base_case_reason(setting.params.local_size_params(graph.num_vertices()));
  for (const auto& fallback : result.diag.fallbacks) CHECK(fallback.reason == local_reason);
#if SSSP_DIAGNOSTICS
  CHECK(counter(result.diag, "outer.constructions") == 1);
  CHECK(counter(result.diag, "local_hierarchy_calls") == calls);
  CHECK(counter(result.diag, "local_hierarchy_radial") == radial);
  CHECK(counter(result.diag, "local_hierarchy_base_case") == base);
#endif
}

const pe::ThresholdSetting& setting_named(std::string_view name) {
  static const auto settings = pe::q03_threshold_settings();
  for (const auto& setting : settings) {
    if (setting.name == name) return setting;
  }
  FAIL("unknown Q-03 setting " << name);
  return settings.front();
}

template <class W>
void run_named_setting(std::string_view name) {
  const auto& setting = setting_named(name);
  // The scaled setting begins at N=1001 while L_N remains 10 through N=1022.
  // Twenty-four 40-vertex clusters plus a 60-vertex tail gives N=1020, so the
  // exact integer test 1020 > 10^3 is true without crossing the L_N step.
  const auto graph =
      name == "q03-scaled-L3-L2" ? clustered_graph<W>(25, 60) : clustered_graph<W>(4);
  REQUIRE(setting.params.outer_applies(graph.num_vertices()));
  for (const Vertex source : {Vertex{0}, static_cast<Vertex>(graph.num_vertices() - 1)}) {
    for (const std::uint64_t seed : {std::uint64_t{0}, std::uint64_t{7}}) {
      review_setting(setting, graph, source, seed);
    }
  }
}

}  // namespace

#define INDEPENDENT_OUTER_CASE(NAME, TYPE, LABEL)                       \
  TEST_CASE("independent outer " NAME " / " LABEL,                      \
            "[differential][paper_experimental][outer_review][slow]") { \
    run_named_setting<TYPE>(NAME);                                      \
  }

INDEPENDENT_OUTER_CASE("q03-outer-forced-b64", std::uint64_t, "uint64");
INDEPENDENT_OUTER_CASE("q03-both-forced-b64-l4", std::uint64_t, "uint64");
INDEPENDENT_OUTER_CASE("q03-both-forced-b1024-l31", std::uint64_t, "uint64");
INDEPENDENT_OUTER_CASE("q03-scaled-L3-L2", std::uint64_t, "uint64");
INDEPENDENT_OUTER_CASE("q03-outer-forced-b64", double, "double");
INDEPENDENT_OUTER_CASE("q03-both-forced-b64-l4", double, "double");
INDEPENDENT_OUTER_CASE("q03-both-forced-b1024-l31", double, "double");
INDEPENDENT_OUTER_CASE("q03-scaled-L3-L2", double, "double");

#undef INDEPENDENT_OUTER_CASE
