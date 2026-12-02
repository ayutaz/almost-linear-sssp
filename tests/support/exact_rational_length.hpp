#pragma once

// Independent bounded exact scalar adapter for P8.  The generic infinity,
// signed-pair, doubling, and ledger semantics belong to the production
// ExactOps core; this adapter only supplies finite scalar arithmetic.

#include <cstdint>
#include <limits>
#include <stdexcept>

namespace sssp::test::p8 {

class Rational {
 public:
  static Rational finite(std::uint64_t numerator, std::uint64_t denominator) {
    if (denominator == 0) throw std::invalid_argument("zero rational denominator");
    return Rational(normalize(numerator, denominator));
  }

  [[nodiscard]] std::uint64_t numerator() const noexcept { return numerator_; }
  [[nodiscard]] std::uint64_t denominator() const noexcept { return denominator_; }

  [[nodiscard]] friend bool operator==(Rational lhs, Rational rhs) noexcept {
    return lhs.numerator_ == rhs.numerator_ && lhs.denominator_ == rhs.denominator_;
  }

  [[nodiscard]] friend bool operator<(Rational lhs, Rational rhs) noexcept {
    return static_cast<unsigned128>(lhs.numerator_) * rhs.denominator_ <
           static_cast<unsigned128>(rhs.numerator_) * lhs.denominator_;
  }

 private:
  __extension__ typedef unsigned __int128 unsigned128;

  static Rational from_raw(unsigned128 numerator, unsigned128 denominator) {
    return Rational(normalize(numerator, denominator));
  }

  struct Raw {
    std::uint64_t numerator;
    std::uint64_t denominator;
  };

  constexpr Rational(Raw raw) noexcept : numerator_(raw.numerator), denominator_(raw.denominator) {}

  static unsigned128 gcd128(unsigned128 lhs, unsigned128 rhs) noexcept {
    while (rhs != 0) {
      const unsigned128 remainder = lhs % rhs;
      lhs = rhs;
      rhs = remainder;
    }
    return lhs;
  }

  static Raw normalize(unsigned128 numerator, unsigned128 denominator) {
    if (denominator == 0) throw std::invalid_argument("zero rational denominator");
    constexpr unsigned128 kU64Max = std::numeric_limits<std::uint64_t>::max();
    const unsigned128 common = gcd128(numerator, denominator);
    numerator /= common;
    denominator /= common;
    if (numerator > kU64Max || denominator > kU64Max) {
      throw std::range_error("bounded rational overflow");
    }
    return Raw{static_cast<std::uint64_t>(numerator), static_cast<std::uint64_t>(denominator)};
  }

  std::uint64_t numerator_;
  std::uint64_t denominator_;

  friend class Backend;
};

struct BitCost {
  unsigned numerator_bits;
  unsigned denominator_bits;
};

class Backend {
 public:
  using scalar_type = Rational;

  [[nodiscard]] Rational zero() const { return Rational::finite(0, 1); }

  [[nodiscard]] Rational finite(std::uint64_t numerator, std::uint64_t denominator) const {
    return Rational::finite(numerator, denominator);
  }

  [[nodiscard]] Rational copy(Rational value) const { return value; }

  [[nodiscard]] Rational add(Rational lhs, Rational rhs) const {
    __extension__ typedef unsigned __int128 unsigned128;
    constexpr unsigned128 kU128Max = ~static_cast<unsigned128>(0);
    const unsigned128 left = static_cast<unsigned128>(lhs.numerator()) * rhs.denominator();
    const unsigned128 right = static_cast<unsigned128>(rhs.numerator()) * lhs.denominator();
    if (left > kU128Max - right) throw std::range_error("bounded rational overflow");
    const unsigned128 denominator = static_cast<unsigned128>(lhs.denominator()) * rhs.denominator();
    return Rational::from_raw(left + right, denominator);
  }

  [[nodiscard]] int compare(Rational lhs, Rational rhs) const {
    if (lhs == rhs) return 0;
    return lhs < rhs ? -1 : 1;
  }

  [[nodiscard]] bool equal(Rational lhs, Rational rhs) const { return lhs == rhs; }

  [[nodiscard]] BitCost bit_cost(Rational value) const noexcept {
    const auto bits = [](std::uint64_t x) {
      unsigned count = 0;
      do {
        ++count;
        x >>= 1;
      } while (x != 0);
      return count;
    };
    return {bits(value.numerator()), bits(value.denominator())};
  }
};

}  // namespace sssp::test::p8
