// Regression 20261127-outer-delete-double (record: cases/20261127-outer-delete-double.json).
//
// Sec 8.1 l.1967-1968 (arXiv 2611.34911v1) deletes a radial edge e = {x, y} with
// w > J_x + J_y + d_e. In calendar units (D-21) this is 2^7 w > J'_x + J'_y + 2^7 d_e, decided by
// outer_radial_deleted. Found by the independent review P4-REVIEW (docs/reviews/P4-REVIEW-outer.md,
// item 10): for double the doublings by 2^7 were exact but the sum J'_x + J'_y + 2^7 d_e was
// rounded, so an edge that the paper deletes was kept.
//
// Minimal input: w = 2^46 + 1, d_e = 2^46, J'_x = 63, J'_y = 64. Exactly,
// 2^7 w = 2^53 + 128 > 63 + 64 + 2^53 = 2^53 + 127, so the edge is deleted; the double sum
// 127 + 2^53 rounded to 2^53 + 128 and the edge was kept. The uint64 overload (128-bit) deletes
// it. A kept edge of this kind breaks the survivor bound w <= 2 (J_x + J_y) of Lemma 8.1 by a
// factor of about 10^14, on which Lemma 8.1's swing bound and realization argument rely.
//
// Every expected value below is the exact rational decision (Python fractions.Fraction, see the
// record), not an output of the implementation.

#include <catch2/catch_test_macros.hpp>
#include <cstdint>
#include <limits>
#include <stdexcept>

#include "paper/outer/outer_states.hpp"

using sssp::paper::outer::outer_radial_deleted;

TEST_CASE("20261127-outer-delete-double: rounded sums no longer keep a deleted edge",
          "[regression][paper][outer_states]") {
  // Minimal case: 2^53 + 128 > 2^53 + 127.
  CHECK(outer_radial_deleted<double>(0x1p46 + 1, 0x1p46, 63.0, 64.0));
  // Integer-valued case of the review's random search: 2^7 (w - d_e) = 768 > 199 + 538 = 737.
  CHECK(outer_radial_deleted<double>(0x1p53 + 6, 0x1p53, 199.0, 538.0));
  // The same with J'_x + J'_y = 768 is equality: kept.
  CHECK_FALSE(outer_radial_deleted<double>(0x1p53 + 6, 0x1p53, 230.0, 538.0));
  // One unit more on the right: 2^53 + 128 < 2^53 + 129, kept.
  CHECK_FALSE(outer_radial_deleted<double>(0x1p46 + 1, 0x1p46, 65.0, 64.0));
  // Equality 2^53 + 128 = 2^53 + 128: kept (l.1967 is strict).
  CHECK_FALSE(outer_radial_deleted<double>(0x1p46 + 1, 0x1p46, 64.0, 64.0));
  // Dyadic: w = 2^45 + 2^-1, d_e = 2^45; 2^52 + 64 > 2^52 + 63.5 (= 31.5 + 32 + 2^52), deleted.
  CHECK(outer_radial_deleted<double>(0x1p45 + 0.5, 0x1p45, 31.5, 32.0));
  // The uint64 overload agrees on the integer cases (its behaviour is unchanged).
  CHECK(outer_radial_deleted<std::uint64_t>((1ULL << 46) + 1, 1ULL << 46, 63, 64));
  CHECK(outer_radial_deleted<std::uint64_t>((1ULL << 53) + 6, 1ULL << 53, 199, 538));
  CHECK_FALSE(outer_radial_deleted<std::uint64_t>((1ULL << 53) + 6, 1ULL << 53, 230, 538));
}

TEST_CASE("20261127-outer-delete-double: subnormal and tiny lengths are compared exactly",
          "[regression][paper][outer_states]") {
  // 2^7 2^-1074 = 2^-1067 = 2^-1068 + 2^-1068: equality, kept.
  CHECK_FALSE(outer_radial_deleted<double>(0x1p-1074, 0.0, 0x1p-1068, 0x1p-1068));
  // 2^-1066 > 2^-1067 + 2^-1068: deleted.
  CHECK(outer_radial_deleted<double>(0x1p-1073, 0.0, 0x1p-1067, 0x1p-1068));
  // 2^7 (1 + 2^-52) = 128 + 2^-45 > 128 + 2^-1074 (J'_y subnormal): deleted.
  CHECK(outer_radial_deleted<double>(1.0 + 0x1p-52, 0.0, 128.0, 0x1p-1074));
  // 2^7 = 128 < 128 + 2^-1074: kept, although 128 + 2^-1074 rounds to 128.
  CHECK_FALSE(outer_radial_deleted<double>(1.0, 0.0, 128.0, 0x1p-1074));
}

// P4-REVIEW item 12: 2^7 w and 2^7 d_e are auxiliary calendar-scaled quantities, not path
// lengths. By the overflow rule (correctness-review 2a, include/sssp/paper.hpp) they must not
// raise std::overflow_error; where they are not doubles the decision is still made exactly.
TEST_CASE("20261127-outer-delete-double: 2^7 w or 2^7 d_e beyond DBL_MAX is decided exactly",
          "[regression][paper][outer_states]") {
  constexpr double kMax = std::numeric_limits<double>::max();
  // The review's example: 2^7 < 2^7 DBL_MAX, kept.
  CHECK_FALSE(outer_radial_deleted<double>(1.0, kMax, 0.0, 0.0));
  // 2^7 DBL_MAX > 2 and > 2 DBL_MAX: deleted.
  CHECK(outer_radial_deleted<double>(kMax, 0.0, 1.0, 1.0));
  CHECK(outer_radial_deleted<double>(kMax, 0.0, kMax, kMax));
  // 2^7 2^1017 = 2^1024 = 2^1023 + 2^1023 (neither side is a double): equality, kept.
  CHECK_FALSE(outer_radial_deleted<double>(0x1p1017, 0.0, 0x1p1023, 0x1p1023));
  // One ulp more: 2^1024 + 2^972 > 2^1024, deleted.
  CHECK(outer_radial_deleted<double>(0x1p1017 + 0x1p965, 0.0, 0x1p1023, 0x1p1023));
  // A subnormal d_e decides: 2^1024 < 2^1024 + 2^-1067, kept.
  CHECK_FALSE(outer_radial_deleted<double>(0x1p1017, 0x1p-1074, 0x1p1023, 0x1p1023));
  // 2^7 (2^1017 + 2^965 - 2^965) = 2^1024: equality, kept; with d_e = 2^965 - 2^913, deleted.
  CHECK_FALSE(outer_radial_deleted<double>(0x1p1017 + 0x1p965, 0x1p965, 0x1p1023, 0x1p1023));
  CHECK(outer_radial_deleted<double>(0x1p1017 + 0x1p965, 0x1p965 - 0x1p913, 0x1p1023, 0x1p1023));
  // J'_x + J'_y = 2 DBL_MAX is not a double either: 2^1023 < 2 DBL_MAX, kept.
  CHECK_FALSE(outer_radial_deleted<double>(0x1p1016, 0.0, kMax, kMax));
  // 2^7 (DBL_MAX - DBL_MAX / 2) = 2^6 DBL_MAX > 2^1024, deleted.
  CHECK(outer_radial_deleted<double>(kMax, kMax / 2, 1.0, 1.0));
  CHECK(outer_radial_deleted<double>(kMax, kMax / 2, 0x1p1023, 0x1p1023));
}

// Infinite values (outside Q-06; never produced by build_outer_states, which takes finite edge
// weights, d_e <= w / 2 for radial edges, and rejects infinite J'). As in D-30 (Sec 5.1): an
// infinite right side keeps the edge (w > +inf is false; with w = +inf too the comparison is
// undecided and the edge is kept, D-? candidate); an infinite w against a finite right side is
// deleted. NaN or a negative value is not a length.
TEST_CASE("20261127-outer-delete-double: infinite and invalid values",
          "[regression][paper][outer_states]") {
  constexpr double kInf = std::numeric_limits<double>::infinity();
  CHECK_FALSE(outer_radial_deleted<double>(1.0, 0.0, kInf, 1.0));
  CHECK_FALSE(outer_radial_deleted<double>(1.0, kInf, 0.0, 0.0));
  CHECK(outer_radial_deleted<double>(kInf, 0.0, 1.0, 1.0));
  CHECK_FALSE(outer_radial_deleted<double>(kInf, 0.0, 1.0, kInf));
  CHECK_FALSE(outer_radial_deleted<double>(kInf, kInf, 0.0, 0.0));
  const double nan = std::numeric_limits<double>::quiet_NaN();
  CHECK_THROWS_AS(outer_radial_deleted<double>(nan, 0.0, 1.0, 1.0), std::invalid_argument);
  CHECK_THROWS_AS(outer_radial_deleted<double>(1.0, 0.0, nan, 1.0), std::invalid_argument);
  CHECK_THROWS_AS(outer_radial_deleted<double>(1.0, -1.0, 1.0, 1.0), std::invalid_argument);
  CHECK_THROWS_AS(outer_radial_deleted<double>(1.0, 0.0, 1.0, -0x1p-1074), std::invalid_argument);
}
