// P8 estimate boundary contracts: multiword H/j and the declared t domain.
// These tests intentionally use only the public Estimate constants/radius APIs; no graph is built.
#include <catch2/catch_test_macros.hpp>

#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

#include "paper/pivots/estimate.hpp"

using sssp::paper::pivots::estimate_constants;
using sssp::paper::pivots::within_radius;

TEST_CASE("p8 estimate constants cover the largest legal t", "[p8][estimate][boundary]") {
  // The API contract is t < 2^32. For t = 2^32 - 1:
  // T = 2^34, t T^2 is below 2^101, and (16t)^5 is below 2^180 but above 2^179.
  constexpr std::uint64_t kLargestT = (std::uint64_t{1} << 32) - 1;
  const auto c = estimate_constants(static_cast<std::size_t>(kLargestT));
  CHECK(c.tau == 34);
  CHECK(c.ell == 100);
  CHECK(c.eta == 180);

  CHECK_THROWS_AS(estimate_constants(static_cast<std::size_t>(std::uint64_t{1} << 32)),
                  std::length_error);
}

TEST_CASE("p8 estimate radius accepts the eta=256 highest limb exactly",
          "[p8][estimate][boundary]") {
  using W = std::uint64_t;

  // eta = 256, j = 2^255: (H+j) Delta / H = 3/2 Delta.
  // With Delta = anchor = 2, the exact threshold is 3.
  const std::vector<std::uint64_t> j_half_h{0, 0, 0, std::uint64_t{1} << 63};
  CHECK(within_radius<W>(3, 2, 0, 256, j_half_h));
  CHECK_FALSE(within_radius<W>(4, 2, 0, 256, j_half_h));

  // All 256 j bits set: the threshold is (2 - 2^-256) Delta.
  // For Delta = 1, d = 1 is inside and d = 2 is outside, without narrowing H or j.
  const std::vector<std::uint64_t> j_max(4, std::numeric_limits<std::uint64_t>::max());
  CHECK(within_radius<W>(1, 1, 0, 256, j_max));
  CHECK_FALSE(within_radius<W>(2, 1, 0, 256, j_max));
}

TEST_CASE("p8 estimate radius rejects bits outside the declared j range",
          "[p8][estimate][boundary]") {
  using W = std::uint64_t;

  // eta = 256 permits four complete words, but not a fifth word.
  const std::vector<std::uint64_t> extra_word{0, 0, 0, 0, 1};
  CHECK_THROWS_AS(within_radius<W>(1, 1, 0, 256, extra_word), std::invalid_argument);

  // eta = 255 permits only bits 0..254 in its fourth word; bit 255 is invalid.
  const std::vector<std::uint64_t> high_invalid{~std::uint64_t{0}, ~std::uint64_t{0},
                                                 ~std::uint64_t{0}, std::uint64_t{1} << 63};
  CHECK_THROWS_AS(within_radius<W>(1, 1, 0, 255, high_invalid), std::invalid_argument);
}
