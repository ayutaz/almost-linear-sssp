#pragma once

// Isolated P8 exact-operation prototype.  A bounded rational adapter can be supplied as the
// finite scalar backend without replacing Len or changing any existing SSSP API.  The ledger
// records explicit model operations; implicit C++ object copies are intentionally not measured.

#include <cstdint>
#include <concepts>
#include <stdexcept>

namespace sssp::paper::model {

/// Finite scalar primitive contract for the isolated exact-operation prototype.
/// ScalarBackend::add must throw std::range_error when its bounded exact domain refuses a result;
/// ExactOps propagates that exception and records one refusal. The existing LenOps contract is not
/// involved, so its std::overflow_error convention is intentionally not part of this prototype.
template <class ScalarBackend>
concept ExactScalarBackend =
    std::copy_constructible<ScalarBackend> &&
    requires(const ScalarBackend backend, typename ScalarBackend::scalar_type lhs,
             typename ScalarBackend::scalar_type rhs) {
      typename ScalarBackend::scalar_type;
      requires std::copy_constructible<typename ScalarBackend::scalar_type>;
      { backend.zero() } -> std::same_as<typename ScalarBackend::scalar_type>;
      { backend.copy(lhs) } -> std::same_as<typename ScalarBackend::scalar_type>;
      { backend.add(lhs, rhs) } -> std::same_as<typename ScalarBackend::scalar_type>;
      { backend.compare(lhs, rhs) } -> std::same_as<int>;
      { backend.equal(lhs, rhs) } -> std::same_as<bool>;
    };

template <ExactScalarBackend ScalarBackend>
class ExactOps {
 public:
  using scalar_backend_type = ScalarBackend;
  using scalar_type = typename ScalarBackend::scalar_type;

  struct ledger_type {
    std::uint64_t additions = 0;
    std::uint64_t comparisons = 0;
    std::uint64_t equalities = 0;
    std::uint64_t copies = 0;
    std::uint64_t doublings = 0;
    std::uint64_t signed_additions = 0;
    std::uint64_t negations = 0;
    std::uint64_t cross_compares = 0;
    std::uint64_t refusals = 0;
  };

  class value_type {
   public:
    [[nodiscard]] bool is_infinite() const noexcept { return infinite_; }
    [[nodiscard]] bool is_finite() const noexcept { return !infinite_; }

    [[nodiscard]] scalar_type finite_value() const {
      if (infinite_) throw std::logic_error("infinity has no finite value");
      return value_;
    }

   private:
    value_type(scalar_type value, bool infinite)
        : value_(value), infinite_(infinite) {}

    scalar_type value_;
    bool infinite_;

    friend class ExactOps;
  };

  class signed_type {
   public:
    signed_type(value_type positive, value_type negative)
        : positive_(positive), negative_(negative) {
      if (positive.is_infinite() || negative.is_infinite()) {
        throw std::invalid_argument("signed pair components must be finite");
      }
    }

    [[nodiscard]] value_type positive() const { return positive_; }
    [[nodiscard]] value_type negative() const { return negative_; }

   private:
    value_type positive_;
    value_type negative_;
  };

  explicit ExactOps(ScalarBackend backend = {}, ledger_type* ledger = nullptr)
      : backend_(backend), ledger_(ledger) {}

  [[nodiscard]] scalar_backend_type& scalar_backend() noexcept { return backend_; }
  [[nodiscard]] const scalar_backend_type& scalar_backend() const noexcept { return backend_; }
  [[nodiscard]] ledger_type* ledger() const noexcept { return ledger_; }

  [[nodiscard]] value_type zero() const { return value_type(backend_.zero(), false); }

  [[nodiscard]] value_type finite(scalar_type value) const { return value_type(value, false); }

  [[nodiscard]] value_type infinity() const { return value_type(backend_.zero(), true); }

  [[nodiscard]] value_type copy(const value_type& value) const {
    count(&ledger_type::copies);
    if (value.is_infinite()) return value;
    return finite(backend_.copy(value.value_));
  }

  /// Finite addition delegates to ScalarBackend::add; a std::range_error is a bounded refusal.
  [[nodiscard]] value_type add(const value_type& lhs, const value_type& rhs) const {
    if (lhs.is_infinite() || rhs.is_infinite()) return infinity();
    count(&ledger_type::additions);
    try {
      return finite(backend_.add(lhs.value_, rhs.value_));
    } catch (const std::range_error&) {
      count(&ledger_type::refusals);
      throw;
    }
  }

  [[nodiscard]] int compare(const value_type& lhs, const value_type& rhs) const {
    if (lhs.is_infinite()) return rhs.is_infinite() ? 0 : 1;
    if (rhs.is_infinite()) return -1;
    count(&ledger_type::comparisons);
    return backend_.compare(lhs.value_, rhs.value_);
  }

  [[nodiscard]] bool less(const value_type& lhs, const value_type& rhs) const {
    return compare(lhs, rhs) < 0;
  }

  [[nodiscard]] bool equal(const value_type& lhs, const value_type& rhs) const {
    if (lhs.is_infinite() || rhs.is_infinite()) {
      return lhs.is_infinite() && rhs.is_infinite();
    }
    count(&ledger_type::equalities);
    return backend_.equal(lhs.value_, rhs.value_);
  }

  [[nodiscard]] value_type double_pow2(value_type value, unsigned count) const {
    if (value.is_infinite()) return value;
    value_type result = value;
    for (unsigned i = 0; i < count; ++i) {
      count(&ledger_type::doublings);
      result = add(result, result);
    }
    return result;
  }

  [[nodiscard]] signed_type signed_add(const signed_type& lhs, const signed_type& rhs) const {
    count(&ledger_type::signed_additions);
    return signed_type(add(lhs.positive(), rhs.positive()),
                       add(lhs.negative(), rhs.negative()));
  }

  [[nodiscard]] signed_type signed_neg(const signed_type& value) const {
    count(&ledger_type::negations);
    return signed_type(value.negative(), value.positive());
  }

  // (a-b) ? (c-d) is decided as (a+d) ? (c+b), without materialising a gap.
  [[nodiscard]] bool signed_less(const signed_type& lhs, const signed_type& rhs) const {
    count(&ledger_type::cross_compares);
    return less(add(lhs.positive(), rhs.negative()), add(rhs.positive(), lhs.negative()));
  }

  [[nodiscard]] bool signed_equal(const signed_type& lhs, const signed_type& rhs) const {
    count(&ledger_type::cross_compares);
    return equal(add(lhs.positive(), rhs.negative()), add(rhs.positive(), lhs.negative()));
  }

 private:
  using counter_member = std::uint64_t ledger_type::*;

  // Counts finite backend primitive calls induced by explicit API composites, plus the explicit
  // composite counters themselves. Infinity flag checks, implicit C++ copies, and scalar
  // bit-cost/gcd metadata work are deliberately outside this model ledger.
  void count(counter_member member) const {
    if (ledger_ != nullptr) ++(ledger_->*member);
  }

  ScalarBackend backend_;
  ledger_type* ledger_;
};

}  // namespace sssp::paper::model
