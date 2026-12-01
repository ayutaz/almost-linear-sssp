// Q-85: calendar keys are auxiliary quantities, not uint64 physical distances.
#include <catch2/catch_test_macros.hpp>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

#include "experimental/paper_experimental/params.hpp"
#include "experimental/paper_experimental/sssp.hpp"
#include "paper/owner/aux_metric.hpp"
#include "paper/owner/calendars.hpp"
#include "paper/owner/owner_distances.hpp"
#include "sssp/detail/wide_integer.hpp"
#include "sssp/graph.hpp"
#include "sssp/result.hpp"
#include "sssp/verify.hpp"

namespace {

using W = std::uint64_t;
using Wide = sssp::detail::UInt128;
namespace pe = sssp::paper_experimental;
namespace owner = sssp::paper::owner;

pe::PaperParams forced(std::uint64_t separator) {
  pe::OuterParams outer;
  outer.threshold = pe::SizeThreshold{0, 0};
  outer.separator = pe::SeparatorRule::constant(separator);
  return {pe::LocalParams{}, outer};
}

// Keep the assertion buildable before the repair, when the actual field is still uint64.
// Passing both operands as runtime wide values avoids a tautological-constant diagnostic;
// the expected integer and exact comparison are unchanged.
void check_scaled(Wide actual, Wide expected) {
  CHECK((actual == expected));
}

void require_exact(const sssp::CsrGraph<W>& g, sssp::Vertex source,
                   const std::vector<W>& expected) {
  for (const W separator : {W{1}, W{3}, W{8}}) {
    INFO("separator=" << separator << " source=" << source);
    sssp::SsspResult<W> result;
    REQUIRE_NOTHROW(result = pe::paper_sssp(g, source, forced(separator), 5));
    REQUIRE(result.dist == expected);
    const auto verified = sssp::verify_sssp(g, source, result, &expected);
    INFO(verified.summary());
    REQUIRE(verified.ok);
    REQUIRE(result.diag.counters.at("mode_b.branch.outer_construction") == 1);
  }
}

owner::AuxGraph<W> single_spoke(W weight) {
  owner::AuxGraph<W> aux;
  aux.hop_bound = 4;
  aux.graph = sssp::CsrGraph<W>::from_edges(2, {{0, 1, weight}});
  aux.input_edge = {0};
  aux.aux_edge = {0};
  aux.aux_vertex = {owner::kAuxRoot, 1};
  aux.input_vertex = {sssp::kNoVertex, 1};
  aux.tree_edges = {0};
  aux.tree_parent = {sssp::kNoVertex, owner::kAuxRoot};
  aux.tree_parent_edge = {sssp::kNoEdge, 0};
  aux.tree_order = {owner::kAuxRoot, 1};
  aux.radius = {0, weight};
  aux.owner_distance = {0, weight};
  return aux;
}

}  // namespace

TEST_CASE("wide scaled keys: finite single-edge distances above the old calendar limit",
          "[regression][paper_experimental][wide_scaled_keys]") {
  // Even the largest tentative backtrack is at most 2^63, below the uint64 sentinel.
  for (const unsigned exponent : {56U, 57U, 60U, 62U}) {
    INFO("exponent=" << exponent);
    const W weight = W{1} << exponent;
    const auto g = sssp::CsrGraph<W>::from_edges(2, {{0, 1, weight}});
    require_exact(g, 0, {0, weight});
    require_exact(g, 1, {weight, 0});
  }
}

TEST_CASE("wide scaled keys: four 2^62 edges preserve every representable source distance",
          "[regression][paper_experimental][wide_scaled_keys]") {
  const W q = W{1} << 62;
  const auto g = sssp::CsrGraph<W>::from_edges(5, {{0, 1, q}, {1, 2, q}, {2, 3, q}, {3, 4, q}});
  for (const sssp::Vertex source : {sssp::Vertex{1}, sssp::Vertex{2}, sssp::Vertex{3}}) {
    std::vector<W> expected(5);
    for (sssp::Vertex v = 0; v < 5; ++v) {
      // A path has a unique simple route; the largest expected distance here is 3 * 2^62.
      expected[v] = q * (source > v ? source - v : v - source);
    }
    require_exact(g, source, expected);
  }
}

TEST_CASE("wide scaled keys: a 2^60 ratio is exact through the forced construction",
          "[regression][paper_experimental][wide_scaled_keys]") {
  const W heavy = W{1} << 60;
  const auto g = sssp::CsrGraph<W>::from_edges(3, {{0, 1, W{1}}, {1, 2, heavy}, {0, 2, heavy + 2}});
  require_exact(g, 0, {0, 1, heavy + 1});
  require_exact(g, 2, {heavy + 1, heavy, 0});
}

TEST_CASE("wide scaled keys: Alg 7 retains keys and metadata beyond 64 bits",
          "[regression][paper][owner_distances][wide_scaled_keys]") {
  const W weight = W{1} << 62;
  const auto aux = single_spoke(weight);
  owner::OwnerDistancesOptions options;
  options.record_emissions = true;
  options.record_arrivals = true;
  options.count_slot_scans = true;
  owner::OwnerDistancesResult<W> result;
  REQUIRE_NOTHROW(result = owner::owner_distances(aux, nullptr, options));
  REQUIRE(result.distance == std::vector<W>{0, weight});
  check_scaled(result.scaled_distance[1], Wide{1} << 69);
  // origin = R = r = 2^62; scaled q = (128 r)/32, U+ is strictly above 128 R.
  check_scaled(result.calendars.width[1], Wide{1} << 64);
  check_scaled(result.calendars.upper[1], Wide{1} << 70);
  CHECK(owner::check_calendars(aux, result.calendars).empty());
  CHECK(owner::check_atoms(aux, result.calendars, result.atoms).empty());
  bool emitted = false;
  for (const auto& [vertex, value] : result.emissions) {
    if (vertex == 1) {
      emitted = true;
      check_scaled(value, Wide{1} << 69);
    }
  }
  CHECK(emitted);
  CHECK(result.max_slot_scans <= 2);
}

TEST_CASE("wide scaled keys: the largest finite physical distance is accepted",
          "[regression][paper_experimental][wide_scaled_keys]") {
  const W edge = (W{1} << 63) - 1;
  const auto g = sssp::CsrGraph<W>::from_edges(3, {{0, 1, edge}, {1, 2, edge}});
  require_exact(g, 0, {0, edge, std::numeric_limits<W>::max() - 1});
}

TEST_CASE("wide scaled keys: an actually unrepresentable physical distance still throws",
          "[regression][paper_experimental][wide_scaled_keys]") {
  const W first = W{1} << 63;
  const auto g = sssp::CsrGraph<W>::from_edges(3, {{0, 1, first}, {1, 2, first - 1}});
  // The unique route to vertex 2 equals 2^64-1, the physical distance sentinel.
  REQUIRE_THROWS_AS(pe::paper_sssp(g, 0, forced(3), 5), std::overflow_error);
}
