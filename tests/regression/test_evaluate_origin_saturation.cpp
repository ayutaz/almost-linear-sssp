// Regression 20261127-evaluate-origin-saturation (record:
// cases/20261127-evaluate-origin-saturation.json), finding F-4 of
// docs/reviews/P4-REVIEW-hierarchy.md.
//
// Sec 4.3 l.794-797 opens a non-root child C at its least due key D0 inside the parent's
// nominal slot [a, b), b = a + nu(P): origin D0 if D0 + S(C) < b, else the largest b - j nu(C)
// <= D0. Under D-23 both D0 + S(C) and b may saturate to the sentinel 2^64 - 1. Evaluate
// compared the two saturated values, took the second rule although the exact sums decide the
// first one, and then either left the parent's slot (std::logic_error "origin rule left the
// parent's slot (Def 4.1 violated)", which the overflow rule excludes: no tentative length of a
// vertex comes near the sentinel) or chose an origin the paper does not choose. Expected (exact
// arithmetic, decided with terms that fit, D0 >= a): D0 + S(C) >= a + nu(P) iff
// S(C) >= nu(P) or D0 - a >= nu(P) - S(C).
//
// All expectations below are derived by hand from Sec 4.1 (masses, links 4 S(C) >= h(P), unit
// tables) and Sec 4.3 (slots, origin rule); none is taken from a run.

#include <catch2/catch_test_macros.hpp>
#include <cstdint>
#include <optional>
#include <span>
#include <stdexcept>
#include <vector>

#include "paper/hierarchy/evaluate.hpp"
#include "paper/hierarchy/ordered_hierarchy.hpp"
#include "sssp/graph.hpp"

namespace {

using W = std::uint64_t;
using sssp::paper::OrderedHierarchy;
using sssp::paper::SeededOrderedHierarchy;
using sssp::paper::StateGraph;
using sssp::paper::StateId;

constexpr W kInf = sssp::WeightTraits<W>::infinity();
constexpr W p57 = W{1} << 57;
constexpr W p60 = W{1} << 60;
constexpr W p61 = W{1} << 61;
constexpr W p63 = W{1} << 63;

/// States 0, 1, 2 (pi = identity, no arcs); C = {1, 2} with height hc and link (1, 2) of
/// length hc; the root R = {0, C} with height hr and link (0, 1) of length 1. Physical edges
/// 0-1 (1) and 1-2 (hc). Offers: state 0 at 0 and state 1 at d1.
struct Instance {
  SeededOrderedHierarchy<W> s;
  sssp::CsrGraph<W> g;
};

Instance make(W hc, W hr, W d1) {
  StateGraph<W> d;
  d.num_states = 3;
  auto h = sssp::paper::make_leaf_forest<W>(d, {0, 1, 2});
  const auto c = sssp::paper::add_internal_node<W>(h, hc, {1, 2}, {{1, 2, hc}});
  sssp::paper::add_internal_node<W>(h, hr, {0, c}, {{0, 1, W{1}}});
  sssp::paper::collect_roots(h);
  Instance in{{}, sssp::CsrGraph<W>::from_edges(3, {{0, 1, 1}, {1, 2, hc}})};
  in.s.hierarchy = std::move(h);
  in.s.sources = {{0, W{0}}};
  in.s.offers = {{0, W{0}}, {1, d1}};
  return in;
}

/// Records the origin chosen when the node over states {1, 2} opens.
class OriginHook : public sssp::paper::EvalHooks<W> {
 public:
  std::optional<W> origin;
  std::optional<W> d0;
  void on_open(std::uint32_t /*node*/, std::span<const StateId> states, W open_key, W org,
               W /*unit*/, W /*mass*/) override {
    if (states.size() == 2 && (states[0] == 1 || states[1] == 1)) {
      d0 = open_key;
      origin = org;
    }
  }
};

}  // namespace

TEST_CASE("20261127-evaluate-origin-saturation: F-4, saturated expiry and slot end",
          "[regression][paper]") {
  // The reviewer's minimal input. h(C) = 5 * 2^57, S(C) = 5 * 2^58, H = h(R) = 2^64 - 2^59.
  // 4 S(C) = 5 * 2^60 < H: C is not linked, nu(C) = h(C), nu(R) = H. Root slots [0, H) and
  // [H, 2H) (end beyond the range). C opens at D0 = H in the second slot; D0 + S(C) =
  // H + 5 * 2^58 < 2H, so the first rule applies: origin D0 = H. State 0 emits 0, state 1 its
  // only offer H, state 2 is never offered anything.
  constexpr W H = kInf - (p57 * 4) + 1;  // 2^64 - 2^59
  static_assert(H == (W{0} - (W{1} << 59)));
  auto in = make(5 * p57, H, H);
  const auto valid = sssp::paper::validate_seeded_ordered_hierarchy(in.s, in.g);
  INFO(valid.summary());
  REQUIRE(valid.ok());
  OriginHook hook;
  sssp::paper::EvalOptions<W> opt;
  opt.hooks = &hook;
  sssp::paper::EvalResult<W> r;
  REQUIRE_NOTHROW(r = sssp::paper::evaluate<W>(in.s, opt));
  REQUIRE(hook.origin.has_value());
  CHECK(*hook.d0 == H);
  CHECK(*hook.origin == H);
  CHECK(r.value == std::vector<W>{0, H, kInf});
}

TEST_CASE("20261127-evaluate-origin-saturation: exact rule choice with linked units",
          "[regression][paper]") {
  // h(C) = 2^61, S(C) = 2^62; h(R) = 2^63 + 2^60. 4 S(C) = 2^64 >= h(R) (a doubling beyond the
  // range counts as larger than every height), so C is linked: the table 2^61, 2^62, 2^63
  // gives nu(C) = 2^61 and nu(R) = 2^63. S(R) = 2^63 + 2^60 + 1 + 2^62 = 13 * 2^60 + 1 is the
  // root's deadline. Root slots [0, 2^63) and [2^63, 2^64) (end beyond the range), so
  // a = 2^63, b = 2^64 and both b and D0 + S(C) (once >= 2^64 - 1) saturate.
  // Supplemental offers are off (D-14, Lemma 4.6 does not use them): with them, registering
  // leaf 0 in the root's first slot posts max{b, 0 + S(0) + g(0, 1)} = 2^63 at rep(C) = 1, so C
  // would open at D0 = 2^63 where nothing saturates. The first slot of the root then passes C
  // (its key D0 >= 2^63 is not due), and C opens in the second slot at the offer D0 of state 1.
  // State 1 emits D0; state 2 receives nothing.
  const auto run = [](W d0) {
    auto in = make(p61, p63 + p60, d0);
    OriginHook hook;
    sssp::paper::EvalOptions<W> opt;
    opt.hooks = &hook;
    opt.supplemental_offers = false;
    sssp::paper::EvalResult<W> r;
    REQUIRE_NOTHROW(r = sssp::paper::evaluate<W>(in.s, opt));
    REQUIRE(hook.origin.has_value());
    CHECK(*hook.d0 == d0);
    CHECK(r.value == std::vector<W>{0, d0, kInf});
    return *hook.origin;
  };
  SECTION("D0 + S(C) = 2^64 - 1 < b: first rule, origin D0") {
    constexpr W d0 = 12 * p60 - 1;
    CHECK(run(d0) == d0);
  }
  SECTION("D0 + S(C) = 2^64 + 5 >= b: second rule, origin b - 2 nu(C) = 12 * 2^60") {
    CHECK(run(12 * p60 + 5) == 12 * p60);
  }
}
