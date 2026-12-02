// Test-only signed-pair boundaries: independently computed integer/fraction differences.
#include <catch2/catch_test_macros.hpp>

#include "paper/model/exact_ops.hpp"
#include "support/exact_rational_length.hpp"

TEST_CASE("p8 exact signed order differs from component order", "[paper][model][p8][exact-ops]") {
  using Backend = sssp::test::p8::Backend;
  using Core = sssp::paper::model::ExactOps<Backend>;
  using Pair = Core::signed_type;
  const Backend scalar;
  const Core ops(scalar);
  const Pair negative(ops.finite(scalar.finite(1, 3)), ops.finite(scalar.finite(2, 3)));
  const Pair same_negative(ops.finite(scalar.finite(3, 3)), ops.finite(scalar.finite(4, 3)));
  const Pair zero(ops.zero(), ops.zero());
  const Pair one(ops.finite(scalar.finite(100, 1)), ops.finite(scalar.finite(99, 1)));
  const Pair two(ops.finite(scalar.finite(2, 1)), ops.zero());

  // -1/3 < 0 and 100-99 < 2-0 despite the reversed positive-component orders.
  REQUIRE(ops.signed_less(negative, zero));
  REQUIRE(ops.signed_equal(negative, same_negative));
  REQUIRE(ops.signed_less(one, two));
  REQUIRE_FALSE(ops.signed_less(two, one));
}
