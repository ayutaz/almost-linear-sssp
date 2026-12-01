#pragma once
// An explicit internal numeric representation, not a new public input format.
// Strict C++20 standard-library integral traits need not recognise __int128. Keep
// that extension explicit instead of specialising standard-library type traits.

#include <type_traits>

namespace sssp::detail {

__extension__ typedef unsigned __int128 UInt128;

template <class W>
inline constexpr bool is_unsigned_integer_v =
    (std::is_integral_v<W> && std::is_unsigned_v<W>) || std::is_same_v<W, UInt128>;

}  // namespace sssp::detail
