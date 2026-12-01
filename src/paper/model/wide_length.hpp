#pragma once
// Wide path lengths shared by the Mode A modules that sum 64-bit lengths along a path of a
// forest (child_order.hpp: link forest F, Sec 4.2; owner_decomposition.hpp: MST T, Sec 5.1).
//
// Integer W: unsigned __int128, so a sum of at most 2^34 lengths below 2^64 is exact. This is
// a numeric representation outside the paper's opaque-real model (deviation candidate, see the
// "Range of the arithmetic" notes of those headers). Floating point W: W itself.
// unsigned __int128 is not ISO C++; the shared declaration in sssp/detail/wide_integer.hpp
// uses __extension__ to keep -Wpedantic quiet. This alias does not widen a 128-bit input again.

#include <type_traits>

#include "sssp/detail/wide_integer.hpp"

namespace sssp::paper {

namespace detail {
using UInt128 = sssp::detail::UInt128;  // compatibility alias for existing forest/tree callers
}  // namespace detail

/// unsigned __int128 for integer W (exact for every forest or tree), W for floating point.
template <class W>
using WideLength = std::conditional_t<sssp::detail::is_unsigned_integer_v<W>, detail::UInt128, W>;

}  // namespace sssp::paper
