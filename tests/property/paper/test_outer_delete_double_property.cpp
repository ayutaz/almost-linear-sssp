// Property test for the deletion test of Sec 8.1 l.1967-1968 (arXiv 2611.34911v1) in calendar
// units (D-21): outer_radial_deleted(w, d_e, J'_x, J'_y) is true iff 2^7 w > J'_x + J'_y + 2^7 d_e.
//
// Reference (written here, independent of the implementation): every finite double is an
// integer multiple of 2^-1074 below 2^1024, so x 2^s 2^1074 (s in {0, 7}) is an integer of at
// most 2105 bits. The reference forms both sides as such integers in a fixed-width big integer
// (no rounding, no overflow) and compares them. It reads the significand with frexp, which the
// implementation must not do (Sec 2 model); this file is the oracle.
//
// Inputs are seeded and built around ties: three of the four values are drawn, the fourth is
// solved for the tie in double arithmetic and then moved by a few ulps, so that the exact sum
// J'_x + J'_y + 2^7 d_e is often not a double (the rounding that P4-REVIEW item 10 found).
// Suites: integers below 2^63, dyadic values in [2^-40, 2^60], tiny values down to the
// subnormal 2^-1074, and the whole finite range biased to its ends, where 2^7 w, 2^7 d_e or
// J'_x + J'_y is often not a double (P4-REVIEW item 12). The uint64 overload is checked on the
// integer suite against the same reference (its behaviour is not changed by
// P3-OUTER-DELETE-DOUBLE).
#include <array>
#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <random>

#include "paper/outer/outer_states.hpp"

using sssp::paper::outer::outer_radial_deleted;

namespace {

constexpr std::size_t kLimbs = 34;  // 2176 bits >= 2105 + 2 (sum of three values)

struct Big {
  std::array<std::uint64_t, kLimbs> limb{};
};

/// x 2^shift 2^1074 for a finite x >= 0.
Big to_big(double x, int shift) {
  Big b;
  if (x == 0.0) return b;
  int e = 0;
  const double fr = std::frexp(x, &e);                      // x = fr 2^e, fr in [1/2, 1)
  auto m = static_cast<std::uint64_t>(std::ldexp(fr, 53));  // x = m 2^(e - 53), m < 2^53
  int pos = e - 53 + 1074 + shift;
  if (pos < 0) {
    m >>= -pos;  // exact: x is a multiple of 2^-1074
    pos = 0;
  }
  const auto q = static_cast<std::size_t>(pos / 64);
  const int r = pos % 64;
  b.limb.at(q) |= m << r;
  if (r != 0 && (m >> (64 - r)) != 0) b.limb.at(q + 1) |= m >> (64 - r);
  return b;
}

Big add(const Big& a, const Big& b) {
  Big c;
  unsigned carry = 0;
  for (std::size_t i = 0; i < kLimbs; ++i) {
    const std::uint64_t s = a.limb[i] + b.limb[i];
    const unsigned c1 = s < a.limb[i] ? 1U : 0U;
    c.limb[i] = s + carry;
    const unsigned c2 = c.limb[i] < s ? 1U : 0U;
    carry = c1 + c2;
  }
  REQUIRE(carry == 0);
  return c;
}

/// -1, 0, 1 as a < b, a = b, a > b.
int compare(const Big& a, const Big& b) {
  for (std::size_t i = kLimbs; i-- > 0;) {
    if (a.limb[i] != b.limb[i]) return a.limb[i] < b.limb[i] ? -1 : 1;
  }
  return 0;
}

/// The exact decision of l.1967 in calendar units, and whether it is a tie.
struct Exact {
  bool deleted;
  bool tie;
};

Exact reference(double w, double d, double jx, double jy) {
  const Big lhs = to_big(w, 7);
  const Big rhs = add(add(to_big(jx, 0), to_big(jy, 0)), to_big(d, 7));
  const int c = compare(lhs, rhs);
  return {c > 0, c == 0};
}

enum class Suite { kInteger, kDyadic, kTiny, kFull };

struct Gen {
  std::mt19937_64 rng;
  Suite suite;

  double draw() {
    std::uniform_int_distribution<int> coin(0, 15);
    if (coin(rng) == 0) return 0.0;
    std::uniform_int_distribution<int> bits(1, 53);
    const int nb = bits(rng);
    std::uniform_int_distribution<std::uint64_t> mant(std::uint64_t{1} << (nb - 1),
                                                      (std::uint64_t{1} << nb) - 1);
    const auto m = static_cast<double>(mant(rng));  // exact: m < 2^53
    int lo = 0;
    int hi = 0;
    switch (suite) {
      case Suite::kInteger:  // m 2^e < 2^63, e >= 0
        lo = 0;
        hi = 63 - nb;
        break;
      case Suite::kDyadic:  // in [2^-40, 2^60]
        lo = -40 - (nb - 1);
        hi = 60 - nb;
        break;
      case Suite::kTiny:  // m 2^e with e >= -1074, below 2^-1000
        lo = -1074;
        hi = -1000 - nb;
        break;
      case Suite::kFull: {  // the whole finite range, biased to its two ends
        std::uniform_int_distribution<int> end(0, 15);
        const int c = end(rng);
        if (c == 0) return std::numeric_limits<double>::max();
        lo = c < 6 ? 1000 - nb : -1074;
        hi = c >= 6 && c < 11 ? -1000 - nb : 1024 - nb;
        break;
      }
    }
    std::uniform_int_distribution<int> ex(lo, hi);
    return std::ldexp(m, ex(rng));
  }

  /// Moves v by k ulps (integers stay integers in the integer suite); clamps at 0.
  double nudge(double v) {
    std::uniform_int_distribution<int> step(-3, 3);
    int k = step(rng);
    if (suite == Suite::kInteger) v = std::nearbyint(v);
    if (suite == Suite::kInteger && v < 0x1p53) {
      v += k;
    } else {
      for (; k > 0; --k) v = std::nextafter(v, std::numeric_limits<double>::infinity());
      for (; k < 0; ++k) v = std::nextafter(v, 0.0);
    }
    if (std::isnan(v) || v < 0.0) return 0.0;
    return std::isinf(v) ? std::numeric_limits<double>::max() : v;  // a solved value overflowed
  }

  /// (w, d, J'_x, J'_y) with one value solved for the tie and nudged (4 in 5 cases).
  std::array<double, 4> instance() {
    std::array<double, 4> v{draw(), draw(), draw(), draw()};
    std::uniform_int_distribution<int> which(0, 4);
    switch (which(rng)) {
      case 0:  // w = d + (J'_x + J'_y) / 2^7
        v[0] = nudge(v[1] + std::ldexp(v[2] + v[3], -7));
        break;
      case 1:  // d = w - (J'_x + J'_y) / 2^7
        v[1] = nudge(v[0] - std::ldexp(v[2] + v[3], -7));
        break;
      case 2:  // J'_x = 2^7 (w - d) - J'_y
        v[2] = nudge(std::ldexp(v[0] - v[1], 7) - v[3]);
        break;
      case 3:  // J'_y = 2^7 (w - d) - J'_x
        v[3] = nudge(std::ldexp(v[0] - v[1], 7) - v[2]);
        break;
      default:  // all four independent
        break;
    }
    return v;
  }
};

struct Tally {
  std::size_t n = 0;
  std::size_t deleted = 0;
  std::size_t ties = 0;
  std::size_t rounded = 0;  // the double sum J'_x + J'_y + 2^7 d_e is not exact
  std::size_t uint64_checked = 0;
  std::size_t beyond_max = 0;  // 2^7 w, 2^7 d_e or J'_x + J'_y is not a double (P4-REVIEW item 12)
};

void run_suite(Suite suite, std::uint64_t seed, std::size_t count, Tally& t) {
  Gen gen{std::mt19937_64{seed}, suite};
  for (std::size_t i = 0; i < count; ++i) {
    const auto [w, d, jx, jy] = gen.instance();
    const Exact ex = reference(w, d, jx, jy);
    const bool got = outer_radial_deleted<double>(w, d, jx, jy);
    if (got != ex.deleted) {
      INFO("seed " << seed << " i " << i << std::hexfloat << " w " << w << " d " << d << " jx "
                   << jx << " jy " << jy << " exact " << ex.deleted);
      CHECK(got == ex.deleted);
    }
    // A solved value may exceed 2^64 (it is still an integer double); compare uint64 below that.
    if (suite == Suite::kInteger && w < 0x1p64 && d < 0x1p64 && jx < 0x1p64 && jy < 0x1p64) {
      const auto u = [](double x) { return static_cast<std::uint64_t>(x); };  // exact: x < 2^64
      ++t.uint64_checked;
      const bool got64 = outer_radial_deleted<std::uint64_t>(u(w), u(d), u(jx), u(jy));
      if (got64 != ex.deleted) {
        INFO("uint64 seed " << seed << " i " << i);
        CHECK(got64 == ex.deleted);
      }
    }
    ++t.n;
    t.deleted += ex.deleted ? 1 : 0;
    t.ties += ex.tie ? 1 : 0;
    const double s = jx + jy + std::ldexp(d, 7);
    t.rounded += !std::isfinite(s) ||
                 compare(to_big(s, 0), add(add(to_big(jx, 0), to_big(jy, 0)), to_big(d, 7))) != 0;
    t.beyond_max += !std::isfinite(std::ldexp(w, 7)) || !std::isfinite(std::ldexp(d, 7)) ||
                    !std::isfinite(jx + jy);
  }
}

/// tie_share: ties must exceed n / tie_share (exact ties are rarer across the whole range).
void check_coverage(const Tally& t, std::size_t tie_share = 100) {
  INFO("n " << t.n << " deleted " << t.deleted << " ties " << t.ties << " rounded " << t.rounded);
  CHECK(t.deleted > t.n / 10);  // both outcomes occur often
  CHECK(t.n - t.deleted > t.n / 10);
  CHECK(t.ties > t.n / tie_share);  // the strict inequality is exercised at equality
  CHECK(t.rounded > t.n / 100);     // the double sum rounds (the case of P4-REVIEW item 10)
}

constexpr std::size_t kPerSeed = 25000;
constexpr std::array<std::uint64_t, 4> kSeeds{1, 2, 3, 20261127};

}  // namespace

TEST_CASE("outer_radial_deleted<double> equals the exact test on integer lengths",
          "[property][paper][outer_states]") {
  Tally t;
  for (const auto seed : kSeeds) run_suite(Suite::kInteger, seed, kPerSeed, t);
  check_coverage(t);
  CHECK(t.uint64_checked > t.n / 2);
}

TEST_CASE("outer_radial_deleted<double> equals the exact test on dyadic lengths",
          "[property][paper][outer_states]") {
  Tally t;
  for (const auto seed : kSeeds) run_suite(Suite::kDyadic, seed, kPerSeed, t);
  check_coverage(t);
}

TEST_CASE("outer_radial_deleted<double> equals the exact test on tiny and subnormal lengths",
          "[property][paper][outer_states]") {
  Tally t;
  for (const auto seed : kSeeds) run_suite(Suite::kTiny, seed, kPerSeed, t);
  check_coverage(t);
}

TEST_CASE("outer_radial_deleted<double> equals the exact test on the whole finite range",
          "[property][paper][outer_states]") {
  Tally t;
  for (const auto seed : kSeeds) run_suite(Suite::kFull, seed, kPerSeed, t);
  check_coverage(t, 1000);
  INFO("beyond DBL_MAX " << t.beyond_max);
  CHECK(t.beyond_max > t.n / 20);
}
