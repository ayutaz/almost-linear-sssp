#pragma once
// D-36 / ADR 0010: seven scaled doublings of uint64 tree distances need wide keys.
#include <type_traits>

#include "sssp/detail/wide_integer.hpp"

namespace sssp::paper {

template <class W>
using CalendarKey =
    std::conditional_t<sssp::detail::is_unsigned_integer_v<W>, sssp::detail::UInt128, W>;

}  // namespace sssp::paper
