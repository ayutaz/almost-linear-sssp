import sys

p = sys.argv[1]
s = open(p).read()


def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)


# 1. Directed-rounding helpers (double only) and interval root distances.
rep(
    """template <class W>
class Arith {
 public:
  using Wide = ForestLength<W>;
""",
    """/// [D candidate, P3-EVAL-DOUBLE-ROUNDING] a + b rounded towards +infinity (up) or towards
/// -infinity (down) for double, without changing the rounding mode: the round-to-nearest sum
/// plus the exact error of TwoSum (Knuth; valid in round-to-nearest without fast-math, which
/// cmake/Warnings.cmake enforces), moved one ulp with nextafter when the error points that way.
/// A sum that is not finite is returned as is.
inline double add_up(double a, double b) {
  const double s = a + b;
  if (!std::isfinite(s)) return s;
  const double bb = s - a;
  const double err = (a - (s - bb)) + (b - bb);
  return err > 0 ? std::nextafter(s, std::numeric_limits<double>::infinity()) : s;
}
inline double add_down(double a, double b) {
  const double s = a + b;
  if (!std::isfinite(s)) return s;
  const double bb = s - a;
  const double err = (a - (s - bb)) + (b - bb);
  return err < 0 ? std::nextafter(s, -std::numeric_limits<double>::infinity()) : s;
}

template <class W>
class Arith {
 public:
  using Wide = ForestLength<W>;
""",
)

open(p, "w").write(s)

s = open(p).read()

# 2. Arith: interval extension and an upward forest distance / charge for double.
rep(
    """  [[nodiscard]] Wide extend(Wide rd, W len) const {
    count(1);
    return rd + Wide{len};
  }
""",
    """  [[nodiscard]] Wide extend(Wide rd, W len) const {
    count(1);
    return rd + Wide{len};
  }
  /// [D candidate] double: rd(child) bounded from below and from above (rounded towards -inf /
  /// +inf), so that lo <= exact rd <= hi. Integer: exact, lo = hi = rd.
  [[nodiscard]] Wide extend_down(Wide rd, W len) const {
    if constexpr (std::is_floating_point_v<W>) {
      count(1);
      return add_down(rd, len);
    } else {
      return extend(rd, len);
    }
  }
  [[nodiscard]] Wide extend_up(Wide rd, W len) const {
    if constexpr (std::is_floating_point_v<W>) {
      count(1);
      return add_up(rd, len);
    } else {
      return extend(rd, len);
    }
  }
""",
)

rep(
    """  [[nodiscard]] Wide forest_distance(Wide rd_a, Wide rd_b, Wide rd_l) const {
    if (rd_a < rd_l || rd_b < rd_l) {
      throw std::logic_error("order_children: root distance decreases along F");
    }
    if constexpr (std::is_floating_point_v<W>) {
      if (!std::isfinite(rd_a) || !std::isfinite(rd_b)) {
        return std::numeric_limits<W>::infinity();
      }
    }
    count(3);
    return (rd_a - rd_l) + (rd_b - rd_l);
  }
""",
    """  [[nodiscard]] Wide forest_distance(Wide rd_a, Wide rd_b, Wide rd_l) const {
    if (rd_a < rd_l || rd_b < rd_l) {
      throw std::logic_error("order_children: root distance decreases along F");
    }
    if constexpr (std::is_floating_point_v<W>) {
      if (!std::isfinite(rd_a) || !std::isfinite(rd_b)) {
        return std::numeric_limits<W>::infinity();
      }
    }
    count(3);
    return (rd_a - rd_l) + (rd_b - rd_l);
  }

  /// [D candidate, P3-EVAL-DOUBLE-ROUNDING] An upper bound on the F path a ~> b from the
  /// enclosures [lo, hi] of the root distances: (hi(a) - lo(l)) + (hi(b) - lo(l)), every
  /// operation rounded towards +inf, so the result is >= the exact F distance (which is
  /// (rd(a) - rd(l)) + (rd(b) - rd(l)) in exact arithmetic). Integer: the exact value.
  [[nodiscard]] Wide forest_distance_up(Wide hi_a, Wide hi_b, Wide lo_l) const {
    if constexpr (std::is_floating_point_v<W>) {
      if (!std::isfinite(hi_a) || !std::isfinite(hi_b)) {
        return std::numeric_limits<W>::infinity();
      }
      count(3);
      return add_up(add_up(hi_a, -lo_l), add_up(hi_b, -lo_l));
    } else {
      return forest_distance(hi_a, hi_b, lo_l);
    }
  }
""",
)

rep(
    """    } else {
      return c + step;
    }
  }
""",
    """    } else {
      return add_up(c, step);  // [D candidate] rounded towards +inf: an upper bound
    }
  }
""",
)

open(p, "w").write(s)

s = open(p).read()

# 3. build_link_forest: enclosures of the root distances.
rep(
    """  lf.root_distance.assign(n, ForestLength<W>{0});
""",
    """  lf.root_distance.assign(n, ForestLength<W>{0});
  lf.root_distance_lo.assign(n, ForestLength<W>{0});
  lf.root_distance_hi.assign(n, ForestLength<W>{0});
""",
)
rep(
    """      lf.root_distance[e.to] = ar.extend(lf.root_distance[from], e.len);
""",
    """      lf.root_distance[e.to] = ar.extend(lf.root_distance[from], e.len);
      lf.root_distance_lo[e.to] = ar.extend_down(lf.root_distance_lo[from], e.len);
      lf.root_distance_hi[e.to] = ar.extend_up(lf.root_distance_hi[from], e.len);
""",
)

# 4. order_children: every F move is charged an upper bound.
rep(
    """    c = ar.charge(
        c, ar.forest_distance(lf.root_distance[a], lf.root_distance[b], lf.root_distance[*l]));
""",
    """    // The nearest-rounded root distances are monotone along a root path (rounding to nearest
    // is monotone), so this is the Def 4.1 H5 check of forest_distance; the charge uses the
    // enclosures (an upper bound for double, the exact value for integers).
    static_cast<void>(
        ar.forest_distance(lf.root_distance[a], lf.root_distance[b], lf.root_distance[*l]));
    c = ar.charge(c, ar.forest_distance_up(lf.root_distance_hi[a], lf.root_distance_hi[b],
                                           lf.root_distance_lo[*l]));
""",
)
rep(
    """  const auto cross_arc = [&](Wide& c, W len) { c = ar.charge(c, Wide{len}); };
""",
    """  const auto cross_arc = [&](Wide& c, W len) { c = ar.charge(c, Wide{len}); };
""",
)
open(p, "w").write(s)
