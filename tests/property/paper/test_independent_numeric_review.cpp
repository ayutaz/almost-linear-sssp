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
#include "paper/hierarchy/child_order.hpp"
#include "paper/hierarchy/evaluate.hpp"
#include "paper/hierarchy/normalize.hpp"
#include "paper/hierarchy/ordered_hierarchy.hpp"
#include "paper/hierarchy/reference_hierarchy.hpp"
#include "paper/local/local_hierarchy.hpp"
#include "paper/outer/outer_states.hpp"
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
  const std::vector<double> expected{big, 0.0, 2.0, 5.0};
  const auto check = [&](sssp::paper::SeededOrderedHierarchy<double> seeded) {
    const auto valid = sssp::paper::validate_seeded_ordered_hierarchy(seeded, graph);
    REQUIRE(valid.ok());
    const auto result = sssp::paper::evaluate(seeded);
    std::vector<double> best(graph.num_vertices(), std::numeric_limits<double>::infinity());
    for (const auto& [state, value] : result.emissions) {
      best[seeded.hierarchy.projection[state]] =
          std::min(best[seeded.hierarchy.projection[state]], value);
    }
    CHECK(best == expected);
  };

  // The local one-state hierarchy exercises the base construction.  The independent
  // threshold-SCC hierarchy below exercises the child-order path that computes F gaps.
  auto local = sssp::paper::local_hierarchy(graph);
  const auto local_native = local.native_entry[1];
  check({std::move(local.hierarchy), {{Vertex{1}, 0.0}}, {{local_native, 0.0}}});

  sssp::paper::StateGraph<double> state_graph;
  state_graph.num_states = graph.num_vertices();
  for (const auto& edge : graph.edges()) {
    state_graph.arcs.push_back({edge.u, edge.v, edge.weight});
    state_graph.arcs.push_back({edge.v, edge.u, edge.weight});
  }
  std::vector<Vertex> projection(graph.num_vertices());
  for (Vertex v = 0; v < graph.num_vertices(); ++v) projection[v] = v;
  auto threshold =
      sssp::paper::build_threshold_scc_hierarchy<double>(std::move(state_graph), projection);
  check({std::move(threshold), {{Vertex{1}, 0.0}}, {{sssp::paper::StateId{1}, 0.0}}});
}

TEST_CASE("independent numeric review D-35: directed gap bounds a wide F star",
          "[property][paper][numeric_review][D35]") {
  using W = double;
  constexpr W big = 0x1p53;
  sssp::paper::StateGraph<W> state_graph;
  state_graph.num_states = 3;
  const std::vector<Vertex> projection{0, 1, 2};
  const auto physical = CsrGraph<W>::from_edges(3, {{0, 1, big}, {0, 2, W{1}}});
  auto hierarchy = sssp::paper::make_leaf_forest<W>(state_graph, projection);
  const auto root =
      sssp::paper::add_internal_node<W>(hierarchy, 0x1p54, {0, 1, 2}, {{0, 1, big}, {0, 2, W{1}}});
  static_cast<void>(root);
  sssp::paper::collect_roots(hierarchy);
  const auto valid = sssp::paper::validate_ordered_hierarchy(hierarchy, physical);
  REQUIRE(valid.ok());

  auto normalized = sssp::paper::normalize(hierarchy);
  sssp::paper::order_children(normalized);
  const auto leaf_one = normalized.node_of_input[1];
  const auto leaf_two = normalized.node_of_input[2];
  const auto earlier = normalized.rank[leaf_one] < normalized.rank[leaf_two] ? leaf_one : leaf_two;
  const auto later = earlier == leaf_one ? leaf_two : leaf_one;
  REQUIRE(normalized.rank[later] == normalized.rank[earlier] + 1);
  REQUIRE(earlier < normalized.gap_next.size());
  // Certificate-only links are valid H5/H6 witnesses.  With no state arcs,
  // successive DFS roots are joined along F rather than by charged light arcs.
  // The F star has paths of lengths 1 and 2^53 from its root.  Sec 4.2's
  // sibling gap must bound the exact walk 1 + 2^53 from above.  Its least
  // representable upper bound is nextafter(2^53, +inf); nearest addition
  // would round down to 2^53.  Check the bound, not a solver-derived value.
  const W least_upper = std::nextafter(big, std::numeric_limits<W>::infinity());
  CHECK(std::isfinite(normalized.gap_next[earlier]));
  CHECK(normalized.gap_next[earlier] >= least_upper);
}

TEST_CASE("independent numeric review D-36: wide calendar keys preserve physical distances",
          "[property][paper_experimental][numeric_review][D36]") {
  using W = std::uint64_t;
  using sssp::paper::outer::outer_radial_deleted;
  const W q = W{1} << 62;
  using Key = sssp::paper::CalendarKey<W>;
  // Sec. 8.1 compares 2^7 w against three nonnegative calendar terms.  The first
  // two cases avoid the equality guards, so the result depends on the exact wide
  // sum; the last case checks equality in the widened calendar-key domain.
  CHECK(outer_radial_deleted<W>(q, W{0}, Key{0}, Key{0}));
  CHECK(outer_radial_deleted<W>(q, W{q / 2}, Key{0}, Key{0}));
  CHECK_FALSE(outer_radial_deleted<W>(q, q, Key{0}, Key{0}));  // equality is kept
  const Key scaled_weight = Key{q} << 7;
  CHECK_FALSE(outer_radial_deleted<W>(q, W{0}, scaled_weight, Key{0}));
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
