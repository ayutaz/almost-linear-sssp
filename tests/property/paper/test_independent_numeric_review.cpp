// Independent probes for post-review numeric deviations D-35 and D-36.

#include <algorithm>
#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstdint>
#include <limits>
#include <utility>
#include <vector>

#include "experimental/paper_experimental/params.hpp"
#include "experimental/paper_experimental/sssp.hpp"
#include "paper/hierarchy/evaluate.hpp"
#include "paper/hierarchy/ordered_hierarchy.hpp"
#include "paper/local/local_hierarchy.hpp"
#include "sssp/graph.hpp"
#include "sssp/verify.hpp"

namespace {

using sssp::CsrGraph;
using sssp::Edge;
using sssp::Vertex;
namespace pe = sssp::paper_experimental;

pe::PaperParams forced_outer(std::uint64_t separator) {
  pe::OuterParams outer;
  outer.threshold = pe::SizeThreshold{0, 0};
  outer.separator = pe::SeparatorRule::constant(separator);
  return {pe::LocalParams{}, outer};
}

}  // namespace

TEST_CASE("independent numeric review D-35: long shared prefixes never emit below delta",
          "[property][paper][numeric_review][D35]") {
  // The exact shortest distances are {2^53, 0, 2, 5}; a rounded root-distance
  // subtraction used to emit 4 for the final vertex.  local_hierarchy supplies
  // the paper's one-state base hierarchy, while these expected values come only
  // from the graph's unique paths.
  constexpr double big = 0x1p53;
  const auto graph = CsrGraph<double>::from_edges(4, {{0, 1, big}, {1, 2, 2.0}, {2, 3, 3.0}});
  auto hierarchy = sssp::paper::local_hierarchy(graph);
  const auto native = hierarchy.native_entry[1];
  sssp::paper::SeededOrderedHierarchy<double> seeded{
      std::move(hierarchy.hierarchy), {{Vertex{1}, 0.0}}, {{native, 0.0}}};
  const auto valid = sssp::paper::validate_seeded_ordered_hierarchy(seeded, graph);
  REQUIRE(valid.ok());
  const auto result = sssp::paper::evaluate(seeded);
  std::vector<double> best(graph.num_vertices(), std::numeric_limits<double>::infinity());
  for (const auto& [state, value] : result.emissions) {
    best[seeded.hierarchy.projection[state]] =
        std::min(best[seeded.hierarchy.projection[state]], value);
  }
  CHECK(best == std::vector<double>{big, 0.0, 2.0, 5.0});
}

TEST_CASE("independent numeric review D-36: wide calendar keys preserve physical distances",
          "[property][paper_experimental][numeric_review][D36]") {
  using W = std::uint64_t;
  const W q = W{1} << 62;
  const auto graph = CsrGraph<W>::from_edges(5, {{0, 1, q}, {1, 2, q}, {2, 3, q}, {3, 4, q}});
  for (const Vertex source : {Vertex{1}, Vertex{2}, Vertex{3}}) {
    std::vector<W> expected(graph.num_vertices());
    for (Vertex v = 0; v < graph.num_vertices(); ++v) {
      expected[v] = q * static_cast<W>(source > v ? source - v : v - source);
    }
    const auto result = pe::paper_sssp(graph, source, forced_outer(3), 5);
    CHECK(result.dist == expected);
    const auto certificate = sssp::verify_sssp(graph, source, result, &expected);
    INFO(certificate.summary());
    REQUIRE(certificate.ok);
    CHECK(result.diag.counters.at("mode_b.branch.outer_construction") == 1);
  }
}
