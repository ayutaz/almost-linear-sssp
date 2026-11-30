#pragma once
// Exact reference for the scaled tests of Sec 6.2 (arXiv 2611.34911v1, l.1486, l.1490-1494) on
// double lengths. Every finite double is a dyadic rational M 2^E with an integer M < 2^53, so a
// product by a power of two or by an integer (H + j) is again M' 2^E' and every comparison can be
// decided exactly in arbitrary-precision integers. Nothing here shares code with
// src/paper/pivots/estimate.cpp: the library keeps (value, exponent) pairs and rounds additions;
// this file never rounds.
//
// Used by tests/property/paper/test_estimate_radius_double_property.cpp and by the regression
// tests of task P3-ESTIMATE-RADIUS-DOUBLE (tests/regression/test_estimate_*.cpp).

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <vector>

namespace sssp::test::exact {

/// Nonnegative integer of any size, little-endian 32-bit limbs, no leading zero limbs.
class BigUint {
 public:
  BigUint() = default;
  explicit BigUint(std::uint64_t v) {
    while (v != 0) {
      limbs_.push_back(static_cast<std::uint32_t>(v & 0xffffffffU));
      v >>= 32U;
    }
  }
  /// The integer with the given little-endian 64-bit words.
  static BigUint from_words(std::span<const std::uint64_t> words) {
    BigUint r;
    for (const std::uint64_t w : words) {
      r.limbs_.push_back(static_cast<std::uint32_t>(w & 0xffffffffU));
      r.limbs_.push_back(static_cast<std::uint32_t>(w >> 32U));
    }
    r.trim();
    return r;
  }

  [[nodiscard]] bool is_zero() const noexcept { return limbs_.empty(); }

  void set_bit(std::size_t b) {
    const std::size_t k = b / 32;
    if (limbs_.size() <= k) limbs_.resize(k + 1, 0);
    limbs_[k] |= std::uint32_t{1} << (b % 32);
  }

  [[nodiscard]] std::size_t popcount() const noexcept {
    std::size_t c = 0;
    for (std::uint32_t l : limbs_) {
      while (l != 0) {
        c += l & 1U;
        l >>= 1U;
      }
    }
    return c;
  }

  /// Number of bits up to the highest one bit (0 for zero).
  [[nodiscard]] std::size_t bit_length() const noexcept {
    if (is_zero()) return 0;
    std::size_t b = 32 * (limbs_.size() - 1);
    for (std::uint32_t l = limbs_.back(); l != 0; l >>= 1U) ++b;
    return b;
  }

  /// Index of the lowest one bit (0 for zero).
  [[nodiscard]] std::size_t lowest_bit() const noexcept {
    for (std::size_t i = 0; i < limbs_.size(); ++i) {
      if (limbs_[i] == 0) continue;
      std::size_t b = 32 * i;
      for (std::uint32_t l = limbs_[i]; (l & 1U) == 0; l >>= 1U) ++b;
      return b;
    }
    return 0;
  }

  [[nodiscard]] BigUint shifted_left(std::size_t bits) const {
    if (is_zero()) return *this;
    BigUint r;
    const std::size_t words = bits / 32;
    const unsigned rem = static_cast<unsigned>(bits % 32);
    r.limbs_.assign(words, 0);
    std::uint32_t carry = 0;
    for (const std::uint32_t l : limbs_) {
      const std::uint64_t v = (static_cast<std::uint64_t>(l) << rem) | carry;
      r.limbs_.push_back(static_cast<std::uint32_t>(v & 0xffffffffU));
      carry = static_cast<std::uint32_t>(v >> 32U);
    }
    if (carry != 0) r.limbs_.push_back(carry);
    r.trim();
    return r;
  }

  friend BigUint operator+(const BigUint& a, const BigUint& b) {
    BigUint r;
    const std::size_t n = std::max(a.limbs_.size(), b.limbs_.size());
    r.limbs_.resize(n + 1, 0);
    std::uint64_t carry = 0;
    for (std::size_t i = 0; i < n; ++i) {
      const std::uint64_t s = carry + (i < a.limbs_.size() ? a.limbs_[i] : 0U) +
                              (i < b.limbs_.size() ? b.limbs_[i] : 0U);
      r.limbs_[i] = static_cast<std::uint32_t>(s & 0xffffffffU);
      carry = s >> 32U;
    }
    r.limbs_[n] = static_cast<std::uint32_t>(carry);
    r.trim();
    return r;
  }

  friend BigUint operator*(const BigUint& a, const BigUint& b) {
    if (a.is_zero() || b.is_zero()) return {};
    BigUint r;
    r.limbs_.assign(a.limbs_.size() + b.limbs_.size(), 0);
    for (std::size_t i = 0; i < a.limbs_.size(); ++i) {
      std::uint64_t carry = 0;
      for (std::size_t k = 0; k < b.limbs_.size(); ++k) {
        const std::uint64_t cur =
            static_cast<std::uint64_t>(a.limbs_[i]) * b.limbs_[k] + r.limbs_[i + k] + carry;
        r.limbs_[i + k] = static_cast<std::uint32_t>(cur & 0xffffffffU);
        carry = cur >> 32U;
      }
      std::size_t pos = i + b.limbs_.size();
      while (carry != 0) {
        const std::uint64_t cur = static_cast<std::uint64_t>(r.limbs_[pos]) + carry;
        r.limbs_[pos] = static_cast<std::uint32_t>(cur & 0xffffffffU);
        carry = cur >> 32U;
        ++pos;
      }
    }
    r.trim();
    return r;
  }

  /// -1, 0, +1 as a < b, a == b, a > b.
  friend int compare(const BigUint& a, const BigUint& b) noexcept {
    if (a.limbs_.size() != b.limbs_.size()) return a.limbs_.size() < b.limbs_.size() ? -1 : 1;
    for (std::size_t i = a.limbs_.size(); i-- > 0;) {
      if (a.limbs_[i] != b.limbs_[i]) return a.limbs_[i] < b.limbs_[i] ? -1 : 1;
    }
    return 0;
  }

 private:
  void trim() {
    while (!limbs_.empty() && limbs_.back() == 0) limbs_.pop_back();
  }

  std::vector<std::uint32_t> limbs_;
};

/// The exact value m 2^e.
struct Dyadic {
  BigUint m;
  std::int64_t e = 0;
};

/// The exact value of a finite nonnegative double (normal or subnormal).
inline Dyadic dyadic(double x) {
  if (!std::isfinite(x) || x < 0) throw std::invalid_argument("dyadic: finite x >= 0 required");
  if (x == 0) return {};
  int ex = 0;
  const double fr = std::frexp(x, &ex);  // x = fr 2^ex, fr in [1/2, 1)
  // fr 2^53 is an integer below 2^53 (exact: scaling by a power of two).
  const auto mant = static_cast<std::uint64_t>(std::ldexp(fr, 53));
  return {BigUint(mant), static_cast<std::int64_t>(ex) - 53};
}

inline Dyadic times_pow2(Dyadic x, std::int64_t k) {
  x.e += k;
  return x;
}

inline Dyadic times(const Dyadic& x, const BigUint& f) {
  return {x.m * f, x.e};
}

inline Dyadic plus(const Dyadic& a, const Dyadic& b) {
  if (a.m.is_zero()) return b;
  if (b.m.is_zero()) return a;
  const std::int64_t e = std::min(a.e, b.e);
  return {a.m.shifted_left(static_cast<std::size_t>(a.e - e)) +
              b.m.shifted_left(static_cast<std::size_t>(b.e - e)),
          e};
}

/// -1, 0, +1 as a < b, a == b, a > b (exact).
inline int compare(const Dyadic& a, const Dyadic& b) {
  if (a.m.is_zero() || b.m.is_zero()) {
    return a.m.is_zero() ? (b.m.is_zero() ? 0 : -1) : 1;
  }
  const std::int64_t e = std::min(a.e, b.e);
  return compare(a.m.shifted_left(static_cast<std::size_t>(a.e - e)),
                 b.m.shifted_left(static_cast<std::size_t>(b.e - e)));
}

/// H + j with H = 2^eta and j given as little-endian words (j < H is the caller's duty).
inline BigUint h_plus_j(unsigned eta, std::span<const std::uint64_t> j) {
  BigUint r = BigUint::from_words(j);
  r.set_bit(eta);
  return r;
}

/// Left side H d of the radius test, exactly.
inline Dyadic radius_lhs(double d, unsigned eta) {
  return times_pow2(dyadic(d), eta);
}

/// Right side (H + j) Delta, Delta = 2^scale a, exactly.
inline Dyadic radius_rhs(double a, unsigned scale, unsigned eta, std::span<const std::uint64_t> j) {
  return times(times_pow2(dyadic(a), scale), h_plus_j(eta, j));
}

/// The exact radius test of Sec 6.2: H d <= (H + j) 2^scale a.
inline bool exact_within_radius(double d, double a, unsigned scale, unsigned eta,
                                std::span<const std::uint64_t> j) {
  return compare(radius_lhs(d, eta), radius_rhs(a, scale, eta, j)) <= 0;
}

/// Z = 4 2^scale a + a, exactly.
inline Dyadic table_value(double a, unsigned scale) {
  return plus(times_pow2(dyadic(a), static_cast<std::int64_t>(scale) + 2), dyadic(a));
}

/// True iff x lies in the closed band [S (1 - n 2^-52), S (1 + n 2^-52)] around S (exact).
/// A sum of n + 1 nonnegative doubles formed by n rounded additions (round to nearest) is within
/// gamma_n S < n 2^-52 S of the exact sum S for n 2^-53 < 1/2, so a comparison of an exact x with
/// that rounded sum can differ from the exact comparison only inside this band.
inline bool in_rounding_band(const Dyadic& x, const Dyadic& s, std::uint64_t n) {
  const BigUint scale(std::uint64_t{1} << 52U);
  const Dyadic lo = times(s, BigUint((std::uint64_t{1} << 52U) - n));
  const Dyadic hi = times(s, BigUint((std::uint64_t{1} << 52U) + n));
  const Dyadic xs = times(x, scale);
  return compare(lo, xs) <= 0 && compare(xs, hi) <= 0;
}

}  // namespace sssp::test::exact
