// D-35: an interval, not a difference of rounded root sums, certifies an F walk.
#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <limits>

#include "paper/hierarchy/child_order.hpp"
#include "paper/hierarchy/normalize.hpp"
#include "paper/hierarchy/ordered_hierarchy.hpp"

namespace {

sssp::paper::LinkForest<double> path_bounds(double first, double second) {
  sssp::paper::StateGraph<double> g;
  g.num_states = 3;
  auto h = sssp::paper::make_leaf_forest<double>(g, {0, 1, 2});
  sssp::paper::add_internal_node<double>(h, std::numeric_limits<double>::max(), {0, 1, 2},
                                         {{0, 1, first}, {1, 2, second}});
  sssp::paper::collect_roots(h);
  return sssp::paper::build_link_forest(sssp::paper::normalize(h));
}

}  // namespace

TEST_CASE("child order bounds: root intervals enclose both rounding directions",
          "[paper][hierarchy][child_order]") {
  // The exact integers 2^53+1 and 2^53+3 lie halfway between adjacent doubles.
  // Ties-to-even rounds the first down and the second up; only one endpoint moves.
  const double prefix = std::ldexp(1.0, 53);
  const auto down = path_bounds(prefix, 1.0);
  CHECK(down.root_distance[2] == prefix);
  CHECK(down.root_distance_lo[2] == prefix);
  CHECK(down.root_distance_hi[2] == prefix + 2.0);
  const auto up = path_bounds(prefix, 3.0);
  CHECK(up.root_distance[2] == prefix + 4.0);
  CHECK(up.root_distance_lo[2] == prefix + 2.0);
  CHECK(up.root_distance_hi[2] == prefix + 4.0);
}

TEST_CASE("child order bounds: positive overflow has a finite lower endpoint",
          "[paper][hierarchy][child_order]") {
  const double maximum = std::numeric_limits<double>::max();
  const auto overflow = path_bounds(maximum, maximum);
  CHECK(overflow.root_distance[2] == std::numeric_limits<double>::infinity());
  CHECK(overflow.root_distance_lo[2] == maximum);
  CHECK(overflow.root_distance_hi[2] == std::numeric_limits<double>::infinity());
  const auto exact = path_bounds(maximum, 0.0);
  CHECK(exact.root_distance_lo[2] == maximum);
  CHECK(exact.root_distance_hi[2] == maximum);
}

TEST_CASE("child order bounds: exact subnormal sums stay exact",
          "[paper][hierarchy][child_order]") {
  const double quantum = std::numeric_limits<double>::denorm_min();
  const auto tiny = path_bounds(quantum, quantum);
  CHECK(tiny.root_distance[2] == 2.0 * quantum);
  CHECK(tiny.root_distance_lo[2] == 2.0 * quantum);
  CHECK(tiny.root_distance_hi[2] == 2.0 * quantum);
}
