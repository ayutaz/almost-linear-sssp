// P8 exact operation contract. Expected fractions are independently
// hand-reduced values; they are never produced by the implementation under test.
#include <catch2/catch_test_macros.hpp>
#include <cstdint>
#include <limits>
#include <stdexcept>

#include "support/exact_rational_length.hpp"

#if __has_include("paper/model/exact_ops.hpp")
#include "paper/model/exact_ops.hpp"
#define SSSP_P8_EXACT_OPS_HEADER 1
#else
#define SSSP_P8_EXACT_OPS_HEADER 0
#endif

namespace {
using sssp::test::p8::Backend;
using sssp::test::p8::Rational;

void require_fraction(Rational value, std::uint64_t numerator, std::uint64_t denominator) {
  REQUIRE(value.numerator() == numerator);
  REQUIRE(value.denominator() == denominator);
}

#if SSSP_P8_EXACT_OPS_HEADER
using Core = sssp::paper::model::ExactOps<Backend>;
using Value = Core::value_type;
using SignedPair = Core::signed_type;
using Ledger = Core::ledger_type;

void require_fraction(const Value& value, std::uint64_t numerator, std::uint64_t denominator) {
  REQUIRE_FALSE(value.is_infinite());
  require_fraction(value.finite_value(), numerator, denominator);
}
#endif
}  // namespace

TEST_CASE("p8 exact rational scalar adapter is bounded and independent",
          "[paper][model][p8][exact-ops]") {
  const Backend scalar;
  require_fraction(scalar.zero(), 0, 1);
  require_fraction(scalar.add(scalar.finite(3, 2), scalar.finite(5, 6)), 7, 3);
  REQUIRE(scalar.compare(scalar.finite(4, 6), scalar.finite(2, 3)) == 0);
  REQUIRE(scalar.equal(scalar.finite(4, 6), scalar.finite(2, 3)));
  REQUIRE_THROWS_AS(scalar.finite(1, 0), std::invalid_argument);
  const Rational largest = scalar.finite(std::numeric_limits<std::uint64_t>::max(), 1);
  REQUIRE_THROWS_AS(scalar.add(largest, scalar.finite(1, 1)), std::range_error);
  const auto cost = scalar.bit_cost(scalar.finite(7, 3));
  REQUIRE(cost.numerator_bits == 3);    // 7 = 111b
  REQUIRE(cost.denominator_bits == 2);  // 3 = 11b
}

TEST_CASE("p8 exact production core boundary is present and non-empty",
          "[paper][model][p8][exact-ops]") {
#if SSSP_P8_EXACT_OPS_HEADER
  STATIC_REQUIRE(requires(Backend scalar, Ledger* ledger) { Core(scalar, ledger); });
  STATIC_REQUIRE(sssp::paper::model::ExactScalarBackend<Backend>);
  STATIC_REQUIRE(requires(Core core, Backend scalar) {
    typename Core::value_type;
    typename Core::signed_type;
    core.zero();
    core.finite(scalar.zero());
    core.infinity();
    core.copy(core.zero());
    core.add(core.zero(), core.zero());
    core.compare(core.zero(), core.zero());
    core.equal(core.zero(), core.zero());
    core.double_pow2(core.zero(), 0u);
    core.signed_add(SignedPair(core.zero(), core.zero()), SignedPair(core.zero(), core.zero()));
    core.signed_neg(SignedPair(core.zero(), core.zero()));
    core.signed_less(SignedPair(core.zero(), core.zero()), SignedPair(core.zero(), core.zero()));
    core.signed_equal(SignedPair(core.zero(), core.zero()), SignedPair(core.zero(), core.zero()));
  });
#else
  FAIL("paper/model/exact_ops.hpp is missing; p8 exact capability tests must not be skipped");
#endif
}

#if SSSP_P8_EXACT_OPS_HEADER
TEST_CASE("p8 exact production core handles finite infinity copy and addition",
          "[paper][model][p8][exact-ops]") {
  Backend scalar;
  Ledger ledger;
  Core ops(scalar, &ledger);
  const Value zero = ops.zero();
  const Value three_halves = ops.finite(scalar.finite(3, 2));
  const Value five_sixths = ops.finite(scalar.finite(5, 6));

  require_fraction(zero, 0, 1);
  require_fraction(ops.copy(three_halves), 3, 2);
  require_fraction(ops.add(three_halves, five_sixths), 7, 3);
  const Value infinity = ops.infinity();
  REQUIRE(infinity.is_infinite());
  REQUIRE(ops.add(infinity, three_halves).is_infinite());
  REQUIRE(ops.add(three_halves, infinity).is_infinite());
  REQUIRE(ledger.copies == 1);
  REQUIRE(ledger.additions == 1);
}

TEST_CASE("p8 exact production core compares finite values and infinity",
          "[paper][model][p8][exact-ops]") {
  Backend scalar;
  Ledger ledger;
  Core ops(scalar, &ledger);
  const Value two = ops.finite(scalar.finite(2, 1));
  const Value four_sixths = ops.finite(scalar.finite(4, 6));
  const Value two_thirds = ops.finite(scalar.finite(2, 3));
  const Value infinity = ops.infinity();

  REQUIRE(ops.compare(two, four_sixths) > 0);
  REQUIRE(ops.equal(four_sixths, two_thirds));
  REQUIRE(ops.less(two_thirds, infinity));
  REQUIRE_FALSE(ops.less(infinity, two_thirds));
  REQUIRE(ops.equal(infinity, infinity));
  REQUIRE_FALSE(ops.equal(two, infinity));
  REQUIRE(ledger.comparisons == 1);
  REQUIRE(ledger.equalities == 1);
}

TEST_CASE("p8 exact production core doubles and refuses bounded overflow",
          "[paper][model][p8][exact-ops]") {
  Backend scalar;
  Ledger ledger;
  Core ops(scalar, &ledger);
  require_fraction(ops.double_pow2(ops.finite(scalar.finite(3, 2)), 3), 12, 1);
  REQUIRE(ops.double_pow2(ops.infinity(), 64).is_infinite());
  REQUIRE(ledger.doublings == 3);

  const Value largest = ops.finite(scalar.finite(std::numeric_limits<std::uint64_t>::max(), 1));
  REQUIRE_THROWS_AS(ops.double_pow2(largest, 1), std::range_error);
  REQUIRE(ledger.refusals == 1);
  REQUIRE(ledger.doublings == 4);
}

TEST_CASE("p8 exact production core uses signed pair cross-add comparison",
          "[paper][model][p8][exact-ops]") {
  Backend scalar;
  Ledger ledger;
  Core ops(scalar, &ledger);
  const SignedPair lhs(ops.finite(scalar.finite(7, 3)), ops.finite(scalar.finite(1, 3)));  // 2
  const SignedPair equal_rhs(ops.finite(scalar.finite(3, 1)), ops.finite(scalar.finite(1, 1)));
  const SignedPair greater_rhs(ops.finite(scalar.finite(4, 1)), ops.finite(scalar.finite(1, 1)));

  REQUIRE(ops.signed_equal(lhs, equal_rhs));
  REQUIRE(ops.signed_less(lhs, greater_rhs));
  REQUIRE_FALSE(ops.signed_less(greater_rhs, lhs));

  const SignedPair component_sum = ops.signed_add(
      lhs, SignedPair(ops.finite(scalar.finite(1, 3)), ops.finite(scalar.finite(2, 3))));
  require_fraction(component_sum.positive(), 8, 3);
  require_fraction(component_sum.negative(), 1, 1);

  const SignedPair negated = ops.signed_neg(lhs);
  require_fraction(negated.positive(), 1, 3);
  require_fraction(negated.negative(), 7, 3);
  REQUIRE(ledger.cross_compares == 3);
  REQUIRE(ledger.signed_additions == 1);
  REQUIRE(ledger.negations == 1);
}

TEST_CASE("p8 exact production core rejects infinite signed components",
          "[paper][model][p8][exact-ops]") {
  Backend scalar;
  Ledger ledger;
  Core ops(scalar, &ledger);
  REQUIRE_THROWS_AS(SignedPair(ops.infinity(), ops.zero()), std::invalid_argument);
  REQUIRE_THROWS_AS(SignedPair(ops.zero(), ops.infinity()), std::invalid_argument);
  REQUIRE(ledger.additions == 0);
  REQUIRE(ledger.doublings == 0);
}
#else
TEST_CASE("p8 exact generic core is required rather than skipped",
          "[paper][model][p8][exact-ops]") {
  FAIL("paper/model/exact_ops.hpp is missing; p8 exact generic-core tests are RED");
}
#endif
