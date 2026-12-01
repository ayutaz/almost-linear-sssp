// The outer state graph, Sec 8.1 (Lemmas 8.1-8.3). See outer_states.hpp.

#include "paper/outer/outer_states.hpp"

#include <array>
#include <cmath>
#include <cstddef>
#include <stdexcept>
#include <string>
#include <type_traits>

#include "paper/owner/calendars.hpp"

namespace sssp::paper::outer {

namespace {

__extension__ typedef unsigned __int128 Wide;  // exact sums of 71-bit values (Q-06)

constexpr unsigned kScaleLog2 = owner::kCalendarScaleLog2;  // J' = 2^7 J (Lemma 7.3)
static_assert(kScaleLog2 == 7);  // the ranges of exact_deleted assume 2^7
constexpr int kScale = static_cast<int>(kScaleLog2);

template <class W>
bool valid_positive(W x) {
  if constexpr (std::is_floating_point_v<W>) {
    return std::isfinite(x) && W{0} < x;
  } else {
    return x != WeightTraits<W>::infinity() && W{0} < x;
  }
}

/// Knuth's TwoSum (round to nearest): s + e = a + b exactly with s = fl(a + b), if s is finite.
void two_sum(double a, double b, double& s, double& e) {
  s = a + b;
  const double bv = s - a;
  e = (a - (s - bv)) + (b - bv);
}

/// Sign (-1, 0, 1) of the exact sum of four doubles whose absolute values sum to at most 2^1018.
/// Grow-Expansion with zero elimination (J. R. Shewchuk, Adaptive Precision Floating-Point
/// Arithmetic and Fast Robust Geometric Predicates, 1997) keeps an expansion
/// with the same exact sum whose components are nonoverlapping and increasing in magnitude; the
/// sign of such an expansion is the sign of its largest component. Every intermediate is at
/// most about the sum of the absolute values, so nothing overflows (TwoSum is exact in the
/// subnormal range too).
int exact_sum_sign(const std::array<double, 4>& terms) {
  std::array<double, 4> h{};
  std::size_t k = 0;
  for (const double b : terms) {
    double q = b;
    std::size_t j = 0;
    for (std::size_t i = 0; i < k; ++i) {
      double s = 0;
      double e = 0;
      two_sum(q, h[i], s, e);
      q = s;
      if (e != 0) h[j++] = e;
    }
    if (q != 0) h[j++] = q;
    k = j;
  }
  if (k == 0) return 0;
  return h[k - 1] > 0 ? 1 : -1;
}

/// l.1967 in calendar units for double: 2^7 w > J'_x + J'_y + 2^7 d_e, decided exactly for every
/// finite non-negative input (the paper's inequality on the reals the doubles denote). Only the
/// doublings 2^7 x and halvings 2^-k x by ldexp (exact unless they overflow or leave the normal
/// range) and additions without rounding error (TwoSum) are used; no log, pow or bit access.
bool exact_deleted(double w, double d, double jx, double jy) {
  // Range 1: every term 2^7 w, 2^7 d, J'_x, J'_y is at most 2^1016 and is formed exactly, so
  // the absolute values sum to at most 2^1018.
  if (w <= 0x1p1009 && d <= 0x1p1009 && jx <= 0x1p1016 && jy <= 0x1p1016) {
    const std::array<double, 4> terms{std::ldexp(w, kScale), -std::ldexp(d, kScale), -jx, -jy};
    return exact_sum_sign(terms) > 0;
  }
  // Range 2: some term t_max exceeds 2^1016. The sum S = 2^7 w - 2^7 d - J'_x - J'_y is taken at
  // scale 2^-16 over the regular inputs (>= 2^-1000: scaled to >= 2^-1016, still normal, so
  // exactly; the scaled absolute values sum to below 2^1017); the tiny inputs (< 2^-1000) are
  // dropped. This decides S > 0 exactly:
  //   * if t_max is one of 2^7 d, J'_x, J'_y and t_max > 2^7 w, both S and the regular sum are
  //     < 0 (no tiny term is positive unless it is 2^7 w <= t_max);
  //   * otherwise 2^7 w = t_max > 2^1016 is regular and the dropped terms are all negative, of
  //     total size T < (2^7 + 2) 2^-1000 < 2^-992. If the regular sum R is <= 0, S <= R <= 0.
  //     If 0 < R < 2^-992, then N = 2^7 w - R, a sum of at most three regular doubles, would
  //     have every binary digit from 2^-992 to 2^963 equal to 1 (2^7 w is a multiple of 2^964,
  //     as w > 2^1009), i.e. 1956 one bits; but N 2^1052 is a sum of three integers of at most
  //     53 one bits each, and the number of one bits is subadditive, so it has at most 159.
  //     Hence R > 0 implies R >= 2^-992 > T and S > 0.
  constexpr double kTiny = 0x1p-1000;
  const auto regular = [](double x, int k) { return x < kTiny ? 0.0 : std::ldexp(x, k); };
  const std::array<double, 4> terms{regular(w, kScale - 16), -regular(d, kScale - 16),
                                    -regular(jx, -16), -regular(jy, -16)};
  return exact_sum_sign(terms) > 0;
}

}  // namespace

template <class W>
bool outer_radial_deleted(W w, W detour, CalendarKey<W> scaled_jx, CalendarKey<W> scaled_jy) {
  if constexpr (std::is_floating_point_v<W>) {
    // l.1967 in calendar units: 2^7 w > J'_x + J'_y + 2^7 d_e (D-21), compared exactly. 2^7 w and
    // 2^7 d_e are auxiliary quantities: they are never rounded and never raise (overflow rule).
    for (const W x : {w, detour, scaled_jx, scaled_jy}) {
      if (std::isnan(x) || x < W{0}) {
        throw std::invalid_argument("outer_radial_deleted: a length is NaN or negative");
      }
    }
    // [D-?, as D-30 for Sec 5.1] Infinite values (outside Q-06; build_outer_states never passes
    // one): w > +inf is false, so an infinite right side keeps the edge, also when w = +inf and
    // the comparison is undecided; an infinite w against a finite right side is deleted.
    if (std::isinf(detour) || std::isinf(scaled_jx) || std::isinf(scaled_jy)) return false;
    if (std::isinf(w)) return true;
    return exact_deleted(w, detour, scaled_jx, scaled_jy);
  } else {
    static_assert(sizeof(W) <= sizeof(std::uint64_t));
    const Wide sw = static_cast<Wide>(w) << kScaleLog2;
    const Wide sd = static_cast<Wide>(detour) << kScaleLog2;
    // A nonnegative term reaching sw already prevents deletion. The remaining terms
    // are then bounded by 71 bits, so their sum cannot wrap with wide J inputs (D-36).
    if (scaled_jx >= sw || scaled_jy >= sw || sd >= sw) return false;
    return static_cast<Wide>(scaled_jx) + static_cast<Wide>(scaled_jy) + sd < sw;
  }
}

template <class W>
OuterStates<W> build_outer_states(const CsrGraph<W>& g, const OwnerDecomposition<W>& od,
                                  const owner::OuterEdgeClassification<W>& cls,
                                  const owner::AuxGraph<W>& aux,
                                  const std::vector<CalendarKey<W>>& scaled_j, Diagnostics* diag) {
  const std::size_t n = g.num_vertices();
  const std::size_t m = g.num_edges();
  const std::size_t na = aux.num_vertices();
  if (od.num_vertices() != n || od.reduced.size() != m) {
    throw std::invalid_argument("build_outer_states: decomposition of a different graph");
  }
  if (cls.edge_class.size() != m || cls.detour.size() != m || cls.name.size() != m) {
    throw std::invalid_argument("build_outer_states: classification of a different graph");
  }
  if (aux.aux_vertex.size() != n || na == 0 || aux.tree_parent.size() != na ||
      aux.tree_parent_edge.size() != na || aux.input_edge.size() != aux.graph.num_edges()) {
    throw std::invalid_argument("build_outer_states: auxiliary graph of a different graph");
  }
  if (scaled_j.size() != na) {
    throw std::invalid_argument("build_outer_states: one scaled J per auxiliary vertex required");
  }
  if (scaled_j[owner::kAuxRoot] != W{0}) {
    throw std::invalid_argument("build_outer_states: J of the root must be 0 (Lemma 7.2)");
  }
  for (Vertex a = 1; a < na; ++a) {
    if (!valid_positive(scaled_j[a])) {
      throw std::invalid_argument("build_outer_states: J of auxiliary vertex " + std::to_string(a) +
                                  " is not finite and positive (Lemma 7.2)");
    }
  }
  for (Vertex v = 0; v < n; ++v) {
    if (od.is_pivot(v) != (aux.aux_vertex[v] == owner::kAuxRoot)) {
      throw std::invalid_argument("build_outer_states: pivots and the auxiliary root disagree");
    }
  }

  OuterStates<W> out;
  out.hop_bound = od.hop_bound;

  // The coordinate J' per input vertex (0 at every pivot, identified with the root a).
  std::vector<CalendarKey<W>> coordinate(n);
  for (Vertex v = 0; v < n; ++v) coordinate[v] = scaled_j[aux.aux_vertex[v]];

  // Step 1 (l.1967-1968): delete radial edges with w > J_x + J_y + d_e, in calendar units.
  const auto edges = g.edges();
  EdgeClassification ec{std::vector<EdgeClass>(m, EdgeClass::kOmitted),
                        std::vector<std::uint32_t>(m, kNoCorridor)};
  out.deleted.assign(m, 0);
  for (EdgeId e = 0; e < m; ++e) {
    const auto& ed = edges[e];
    switch (cls.edge_class[e]) {
      case owner::OuterEdgeClass::kOmitted:
        break;
      case owner::OuterEdgeClass::kMacro:
        ec.edge_class[e] = EdgeClass::kMacro;
        ec.macro_key[e] = cls.name[e];  // the route name, replaced in Sec 8.2 (l.2077)
        break;
      case owner::OuterEdgeClass::kRadial:
        if (outer_radial_deleted(ed.weight, cls.detour[e], coordinate[ed.u], coordinate[ed.v])) {
          out.deleted[e] = 1;
          ++out.num_deleted;
        } else {
          ec.edge_class[e] = EdgeClass::kRadial;
        }
        break;
    }
  }

  // Step 2 (l.1973-1983): Def 5.4 with coordinate J' and K = 16.
  out.states = build_radial_states(g, coordinate, ec, kOuterShellRatioLog2, diag);
  auto& st = out.states;
  out.num_ordinary_states = st.num_states();
  out.num_ordinary_arcs = st.graph.arcs.size();
  out.num_ordinary_blocks = st.num_blocks;
  out.arc_kind.assign(out.num_ordinary_arcs, OuterArcKind::kOrdinary);

  // Step 3 (l.1984-1997): the physical owner tree from T' and the special states.
  out.owner_parent.assign(n, kNoVertex);
  out.owner_parent_edge.assign(n, kNoEdge);
  for (Vertex a = 1; a < na; ++a) {
    const Vertex v = aux.input_vertex[a];
    const EdgeId e = aux.input_edge[aux.tree_parent_edge[a]];
    const auto& ed = edges[e];
    if (ed.u != v && ed.v != v) {
      throw std::invalid_argument("build_outer_states: T' edge does not meet its vertex");
    }
    out.owner_parent[v] = ed.u == v ? ed.v : ed.u;
    out.owner_parent_edge[v] = e;
  }
  out.special_inward.assign(n, kNoState);
  out.special_outward.assign(n, kNoState);
  const auto add_state = [&](Vertex v, Phase ph) {
    const auto id = static_cast<StateId>(st.projection.size());
    st.projection.push_back(v);
    st.phase.push_back(ph);
    st.window.push_back(0);
    st.block.push_back(static_cast<std::uint32_t>(st.num_blocks++));  // singleton (l.1998)
    return id;
  };
  for (Vertex v = 0; v < n; ++v) {
    if (od.is_pivot(v)) continue;
    out.special_inward[v] = add_state(v, Phase::kInward);
    out.special_outward[v] = add_state(v, Phase::kOutward);
  }
  st.graph.num_states = st.projection.size();
  const auto add_arc = [&](StateId t, StateId h, W len, EdgeId e, OuterArcKind kind) {
    st.graph.arcs.push_back({t, h, len});
    st.arc_kind.push_back(RadialArcKind::kOwnerTree);
    st.arc_edge.push_back(e);
    out.arc_kind.push_back(kind);
  };
  for (Vertex v = 0; v < n; ++v) {
    if (od.is_pivot(v)) continue;
    const Vertex p = out.owner_parent[v];
    const EdgeId e = out.owner_parent_edge[v];
    const W w = edges[e].weight;
    const bool parent_is_pivot = od.is_pivot(p);
    // l.1985: an ordinary inward copy of v may enter v_in at zero.
    for (const StateId c : {st.native_inward[v], st.lower_inward[v]}) {
      if (c != kNoState) add_arc(c, out.special_inward[v], W{0}, kNoEdge, OuterArcKind::kTreeEntry);
    }
    // l.1986-1987: inward tree states move to their parents, ending at the ordinary inward
    // pivot copy.
    add_arc(out.special_inward[v], parent_is_pivot ? st.native_inward[p] : out.special_inward[p], w,
            e, OuterArcKind::kInwardTree);
    // l.1987-1989: from the ordinary outward pivot copy down the tree of outward tree states;
    // entered only from the parent tree state or the owner pivot.
    add_arc(parent_is_pivot ? st.native_outward[p] : out.special_outward[p], out.special_outward[v],
            w, e, OuterArcKind::kOutwardTree);
    // l.1988: at v the outward tree state may enter the native outward copy at zero.
    add_arc(out.special_outward[v], st.native_outward[v], W{0}, kNoEdge, OuterArcKind::kTreeExit);
  }

  // Step 4 (l.1998-2000): Sec 5.3 on the augmented graph.
  out.joins = compute_joins(od, st, diag);

  if (diag != nullptr) {
    SSSP_COUNT(++diag->counters["outer_states.calls"]);
    SSSP_COUNT(diag->counters["outer_states.edges_scanned"] += m);
    SSSP_COUNT(diag->counters["outer_states.deleted_radial_edges"] += out.num_deleted);
    SSSP_COUNT(diag->counters["outer_states.special_states"] +=
               st.num_states() - out.num_ordinary_states);
    SSSP_COUNT(diag->counters["outer_states.special_arcs"] +=
               st.graph.arcs.size() - out.num_ordinary_arcs);
    SSSP_COUNT(diag->counters["outer_states.states"] += st.num_states());
    SSSP_COUNT(diag->counters["outer_states.arcs"] += st.graph.arcs.size());
  }
  return out;
}

template bool outer_radial_deleted<std::uint64_t>(std::uint64_t, std::uint64_t,
                                                  CalendarKey<std::uint64_t>,
                                                  CalendarKey<std::uint64_t>);
template bool outer_radial_deleted<double>(double, double, CalendarKey<double>,
                                           CalendarKey<double>);
template OuterStates<std::uint64_t> build_outer_states<std::uint64_t>(
    const CsrGraph<std::uint64_t>&, const OwnerDecomposition<std::uint64_t>&,
    const owner::OuterEdgeClassification<std::uint64_t>&, const owner::AuxGraph<std::uint64_t>&,
    const std::vector<CalendarKey<std::uint64_t>>&, Diagnostics*);
template OuterStates<double> build_outer_states<double>(
    const CsrGraph<double>&, const OwnerDecomposition<double>&,
    const owner::OuterEdgeClassification<double>&, const owner::AuxGraph<double>&,
    const std::vector<CalendarKey<double>>&, Diagnostics*);

}  // namespace sssp::paper::outer
