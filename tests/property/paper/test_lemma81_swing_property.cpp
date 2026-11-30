// Lemma 8.1 (Sec 8.1, txt l.2002-2026) of arXiv 2611.34911v1, exhaustively on small graphs
// [P4-PROPERTY-OUTER].
//
// Statement (with J from Lemma 7.2, K = 16 and the deletion test w > J_x + J_y + d_e):
//   (1) the surviving radial edges satisfy w <= 2 (J_x + J_y);
//   (2) every globally shortest radial run, split at a minimum coordinate, has inward and
//       outward oscillation at most a factor of 16 (the "swing");
//   (3) the ordinary graph realizes every geodesic;
//   (4) the augmented macro-free block quotient is acyclic.
// The proof of (2) rests on a segment claim: a geodesic radial segment with peak coordinate
// M > 0 cannot have both endpoint coordinates <= M / 16, since the two owner spokes and the
// pivot detours would be strictly shorter (l.2009-2013). The text before the lemma adds that a
// deleted edge has a strictly shorter physical route (l.1967-1968) and that the uncut owner tree
// edges survive (l.1969-1970).
//
// Already covered elsewhere (not repeated in kind, only in domain): test_outer_states_property.cpp
// checks the exact deletion set, (1), the owner tree edges and (4) on seeded families;
// tests/differential/paper/test_outer_states_vs_dijkstra.cpp checks (3) and the swing (2) on
// the reference trees and, for N <= 7, every simple shortest path of seeded families.
// New here:
//   * every connected simple graph, for every b in 1 .. N + 1 and the paper's outer
//     b = L_N^64 (b = 0 in the case description), with exact P = 1 names and with NameRoutes:
//     N <= 3 with {1, 2, 40, 200, 1500} (J ratios above 16 and 256 and in (128, 256]: shells,
//     far transfers, swings, near edges close to K^2)
//     and N = 4 with {2, 3, 6} (the smallest size with deleted radial edges: J_x < R_x through
//     a chord); [slow] adds the double run of N = 4 with {2, 3, 6}, N = 4 with
//     {1, 2, 40, 1500} and {2, 3, 6, 100}, and N = 5 with {1, 40};
//   * the segment claim itself, strict: 16 max(J_x, J_y) > M on every radial geodesic x .. y
//     (every subpath of every radial run of every shortest path), which is stronger than the
//     swing bound and is checked together with it;
//   * deleted edges: d_G(x, y) < w for every deleted edge, against Floyd-Warshall on G;
//   * the premises of the proof, so that a failure can be placed (Lemma 7.2: the coordinate is
//     2^7 times the G' distance and |J_x - J_y| <= 3 w / 2 on radial edges; Sec 7.1: 2 d_e <= w
//     on interowner radial edges and d_e = 0 on intraowner ones);
//   * seeded random graphs on 5..8 vertices through the shrinking driver (shrink_support.hpp).
//
// All lengths are compared as exact integer images (unsigned __int128; doubles are
// quarter-integers, Q-55 plan A). Inputs outside the precondition (disconnected) are skipped.

#include <algorithm>
#include <catch2/catch_template_test_macros.hpp>
#include <catch2/catch_test_macros.hpp>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <optional>
#include <set>
#include <sstream>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

#include "paper/local/radial_states.hpp"
#include "paper/model/random.hpp"
#include "paper/outer/outer_states.hpp"
#include "paper/owner/aux_metric.hpp"
#include "paper/owner/owner_distances.hpp"
#include "property/paper/shrink_support.hpp"
#include "sssp/graph.hpp"
#include "support/enumerate.hpp"
#include "support/prng.hpp"
#include "unit/paper/outer/outer_states_test_support.hpp"

using sssp::Edge;
using sssp::EdgeId;
using sssp::Vertex;
using sssp::paper::EdgeClass;
using sssp::paper::RadialArcKind;
using sssp::paper::StateId;
using sssp::paper::outer::build_outer_states;
using sssp::paper::outer::OuterArcKind;
using sssp::paper::owner::OuterEdgeClass;
namespace sh = sssp::test::shrink;
namespace to = sssp::test::outer;
using to::Exact;
using to::exact;
using to::kExactInf;

namespace {

struct Coverage {
  std::uint64_t instances = 0;
  std::uint64_t multi_pivot = 0;
  std::uint64_t deleted = 0;  // radial edges deleted by l.1967
  std::uint64_t deleted_interowner = 0;
  std::uint64_t survivors = 0;  // surviving radial edges
  std::uint64_t near_wide = 0;  // ... with 0 < 128 J_lo < J_hi <= 256 J_lo (near, > K^2 / 2)
  std::uint64_t far_edges = 0;  // ... with 0 < 256 J_lo < J_hi (far)
  std::uint64_t segments = 0;   // radial geodesics x .. y with >= 1 edge
  std::uint64_t interowner_segments = 0;  // ... using an interowner radial edge
  std::uint64_t peaked_segments = 0;      // ... with peak M >= 2 max(J_x, J_y)
  std::uint64_t swinging_segments = 0;    // ... with max J >= 16 min J (a ratio of a full K)
  std::uint64_t sources = 0;
  std::uint64_t special_minima = 0;  // a vertex whose least state distance is at a special state
  Exact worst_num = 0;               // largest peak ratio M / max(J_x, J_y) seen, as a fraction
  Exact worst_den = 1;
};

/// The inputs of Sec 8.1 by Alg 8 l.8-11, as to::make_outer_case but without diagnostics
/// (the counters dominate the run time of the exhaustive loops).
template <class W>
to::OuterCase<W> build_case(std::size_t n, const std::vector<Edge<W>>& edges, std::size_t b,
                            to::Names names, std::uint64_t seed) {
  namespace ow = sssp::paper::owner;
  to::OuterCase<W> c;
  c.n = n;
  c.edges = edges;
  c.g = sssp::CsrGraph<W>::from_edges(n, edges);
  c.od = sssp::paper::owner_decomposition(c.g, b);
  if (names == to::Names::kExactP1) {
    const auto pe = ow::projected_interowner_edges(c.g, c.od);
    c.cls = ow::classify_outer_edges(c.g, c.od, pe, to::exact_names(pe.instance));
  } else {
    sssp::paper::model::WordRng rng(seed);
    c.cls = ow::classify_interowner_edges(c.g, c.od, rng, {}, nullptr);
  }
  c.aux = ow::build_aux_graph(c.g, c.od, c.cls);
  c.jr = ow::owner_distances(c.aux, nullptr, ow::OwnerDistancesOptions{});
  return c;
}

/// All-pairs exact physical distances on G (Floyd-Warshall).
template <class W>
std::vector<std::vector<Exact>> all_pairs(const to::OuterCase<W>& c) {
  std::vector<std::vector<Exact>> d(c.n, std::vector<Exact>(c.n, kExactInf));
  for (Vertex v = 0; v < c.n; ++v) d[v][v] = 0;
  for (const auto& e : c.edges) {
    const Exact w = exact(e.weight);
    d[e.u][e.v] = std::min(d[e.u][e.v], w);
    d[e.v][e.u] = std::min(d[e.v][e.u], w);
  }
  for (std::size_t k = 0; k < c.n; ++k) {
    for (std::size_t i = 0; i < c.n; ++i) {
      if (d[i][k] == kExactInf) continue;
      for (std::size_t j = 0; j < c.n; ++j) {
        if (d[k][j] != kExactInf) d[i][j] = std::min(d[i][j], d[i][k] + d[k][j]);
      }
    }
  }
  return d;
}

std::string str(Exact x) {
  return std::to_string(static_cast<std::uint64_t>(x));
}

/// (2) and the segment claim on a radial geodesic with vertex coordinates js (>= 2 entries).
std::optional<std::string> segment_violation(const std::vector<Exact>& js, Coverage* cov) {
  const Exact peak = *std::ranges::max_element(js);
  const Exact lo = *std::ranges::min_element(js);
  const Exact ends = std::max(js.front(), js.back());
  // Segment claim (l.2009-2013): not both endpoints <= M / 16, i.e. 16 max(J_x, J_y) > M.
  if (peak > 0 && !(16 * ends > peak)) {
    return "radial geodesic with both endpoint coordinates <= peak / 16 (peak " + str(peak) +
           ", endpoints " + str(js.front()) + ", " + str(js.back()) + ")";
  }
  // Swing (l.2014-2018), split at every minimum: J <= 16 x running minimum on the prefix and
  // 16 J >= running maximum on the suffix.
  for (std::size_t m = 0; m < js.size(); ++m) {
    if (js[m] != lo) continue;
    Exact run_min = kExactInf;
    for (std::size_t t = 0; t <= m; ++t) {
      run_min = std::min(run_min, js[t]);
      if (js[t] > 16 * run_min) return "inward prefix exceeds 16 x its running minimum";
    }
    Exact run_max = 0;
    for (std::size_t t = m; t < js.size(); ++t) {
      run_max = std::max(run_max, js[t]);
      if (16 * js[t] < run_max) return "outward suffix drops below 1/16 of its running maximum";
    }
  }
  if (cov != nullptr) {
    ++cov->segments;
    if (peak >= 2 * ends) ++cov->peaked_segments;
    if (lo > 0 && peak >= 16 * lo) ++cov->swinging_segments;
    if (ends > 0 && peak * cov->worst_den > cov->worst_num * ends) {
      cov->worst_num = peak;
      cov->worst_den = ends;
    }
  }
  return std::nullopt;
}

/// Lemma 8.1 and the statements around it on one built case.
template <class W>
std::optional<std::string> check_case(const to::OuterCase<W>& c, Coverage* cov) {
  const auto os = build_outer_states(c.g, c.od, c.cls, c.aux, c.jr.scaled_distance);
  const auto& st = os.states;
  const auto J = to::reference_j(c);  // independent Dijkstra on G'
  const auto d = all_pairs(c);
  const std::size_t m = c.g.num_edges();
  std::ostringstream msg;

  // Premises (Lemma 7.2, Sec 7.1).
  for (Vertex v = 0; v < c.n; ++v) {
    if (exact(st.coordinate[v]) != to::kScale * J[v]) return "premise: coordinate != 2^7 J";
  }
  for (EdgeId e = 0; e < m; ++e) {
    if (c.cls.edge_class[e] != OuterEdgeClass::kRadial) continue;
    const auto& ed = c.g.edge(e);
    const Exact w = exact(ed.weight);
    const Exact gap = J[ed.u] > J[ed.v] ? J[ed.u] - J[ed.v] : J[ed.v] - J[ed.u];
    if (2 * gap > 3 * w) return "premise (Lemma 7.2): |J_x - J_y| > 3 w / 2 on a radial edge";
    const Exact de = exact(c.cls.detour[e]);
    if (c.od.owner[ed.u] == c.od.owner[ed.v] ? de != 0 : 2 * de > w) {
      return "premise (Sec 7.1): radial edge with 2 d_e > w, or intraowner with d_e != 0";
    }
  }

  // Deletion (l.1967-1970) and (1).
  for (EdgeId e = 0; e < m; ++e) {
    const auto& ed = c.g.edge(e);
    const Exact w = exact(ed.weight);
    const bool radial = c.cls.edge_class[e] == OuterEdgeClass::kRadial;
    const bool expect = radial && w > J[ed.u] + J[ed.v] + exact(c.cls.detour[e]);
    if ((os.deleted[e] != 0) != expect) {
      msg << "edge " << e << ": deleted = " << int{os.deleted[e]} << ", l.1967 says " << expect;
      return msg.str();
    }
    if (expect && !(d[ed.u][ed.v] < w)) {
      msg << "deleted edge " << e << " has no strictly shorter physical route";
      return msg.str();
    }
    if (radial && !expect && !(w <= 2 * (J[ed.u] + J[ed.v]))) {
      msg << "(1): surviving radial edge " << e << " with w > 2 (J_x + J_y)";
      return msg.str();
    }
    if (cov != nullptr && expect) {
      ++cov->deleted;
      if (c.od.owner[ed.u] != c.od.owner[ed.v]) ++cov->deleted_interowner;
    }
    if (cov != nullptr && radial && !expect) ++cov->survivors;
  }
  for (const EdgeId e : c.od.tree_edges) {
    if (c.od.cut[e] == 0 && os.deleted[e] != 0) return "an uncut owner tree edge was deleted";
  }

  // Hypothesis of the lemma (l.1973-1976): the two-shell construction on J with K = 16. Near
  // components are the components of the surviving radial edges with both coordinates positive
  // and ratio <= K^2 = 256; a = the least J of the component and a 16^i <= J_v < a 16^(i+1) for
  // the native shell i. (The swing on these small inputs stays far below 16, so this is what
  // pins K: a smaller K would still realize their geodesics.)
  if (st.shell_ratio_log2 != 4) return "hypothesis: the shell ratio K is not 16";
  {
    std::vector<Vertex> parent(c.n);
    for (Vertex v = 0; v < c.n; ++v) parent[v] = v;
    const auto find = [&](Vertex x) {
      while (parent[x] != x) x = parent[x] = parent[parent[x]];
      return x;
    };
    for (EdgeId e = 0; e < m; ++e) {
      if (st.classification.edge_class[e] != EdgeClass::kRadial) continue;
      const auto& ed = c.g.edge(e);
      const Exact lo = std::min(J[ed.u], J[ed.v]);
      const Exact hi = std::max(J[ed.u], J[ed.v]);
      if (lo > 0 && hi <= 256 * lo) parent[find(ed.u)] = find(ed.v);
      if (cov != nullptr && lo > 0) {
        cov->near_wide += 128 * lo < hi && hi <= 256 * lo ? 1 : 0;
        cov->far_edges += hi > 256 * lo ? 1 : 0;
      }
    }
    std::vector<Exact> anchor(c.n, kExactInf);
    for (Vertex v = 0; v < c.n; ++v) {
      if (J[v] > 0) anchor[find(v)] = std::min(anchor[find(v)], J[v]);
    }
    for (Vertex v = 0; v < c.n; ++v) {
      if (J[v] == 0) {
        if (st.near_component[v] != sssp::paper::kNoNearComponent) {
          return "hypothesis: a zero coordinate in a near component";
        }
        continue;
      }
      for (Vertex u = 0; u < v; ++u) {
        if (J[u] > 0 && (find(u) == find(v)) != (st.near_component[u] == st.near_component[v])) {
          return "hypothesis: near components differ from ratio <= 256 on radial edges";
        }
      }
      const Exact a = anchor[find(v)];
      if (exact(st.component_anchor[st.near_component[v]]) != to::kScale * a) {
        return "hypothesis: the anchor of a near component is not its least J";
      }
      Exact low = a;
      for (std::uint32_t i = 0; i < st.shell[v]; ++i) low *= 16;
      if (!(low <= J[v] && J[v] < 16 * low)) {
        msg << "hypothesis: vertex " << v << " in shell " << st.shell[v] << " outside [a 16^i, a "
            << "16^(i+1))";
        return msg.str();
      }
    }
  }

  // (2) and the segment claim: every radial geodesic, by DFS from every vertex over surviving
  // radial edges with every prefix shortest (a subpath of a shortest path is shortest).
  const auto& ec = st.classification.edge_class;
  std::vector<Vertex> path;
  std::vector<std::uint8_t> on(c.n, 0);
  std::optional<std::string> bad;
  std::string bad_path;  // the radial geodesic on which `bad` was found
  const auto dfs = [&](auto&& self, Vertex x, Vertex u, Exact len, bool cross) -> void {
    for (const auto& arc : c.g.arcs(u)) {
      if (bad || on[arc.to] != 0 || ec[arc.edge] != EdgeClass::kRadial) continue;
      const Exact next = len + exact(arc.weight);
      if (next != d[x][arc.to]) continue;
      const bool cr = cross || c.od.owner[u] != c.od.owner[arc.to];
      on[arc.to] = 1;
      path.push_back(arc.to);
      std::vector<Exact> js;
      js.reserve(path.size());
      for (const Vertex v : path) js.push_back(J[v]);
      bad = segment_violation(js, cov);
      if (bad) {
        for (const Vertex v : path) bad_path += (bad_path.empty() ? "" : "-") + std::to_string(v);
      }
      if (cov != nullptr && cr) ++cov->interowner_segments;
      if (!bad) self(self, x, arc.to, next, cr);
      path.pop_back();
      on[arc.to] = 0;
    }
  };
  for (Vertex x = 0; x < c.n && !bad; ++x) {
    path.assign(1, x);
    on[x] = 1;
    dfs(dfs, x, x, 0, false);
    on[x] = 0;
  }
  if (bad) return "(2) on radial geodesic " + bad_path + ": " + *bad;

  // (3): from the native inward copy of every source the least distance over the ordinary
  // copies of v is d(s, v), in the ordinary graph and with the special states (whose arcs
  // project to physical walks, so every state is >= the distance of its vertex, l.1994).
  const std::size_t s_count = st.num_states();
  std::vector<to::XArc> all;
  std::vector<to::XArc> ordinary;
  for (std::size_t a = 0; a < st.graph.arcs.size(); ++a) {
    const auto& arc = st.graph.arcs[a];
    const to::XArc x{arc.tail, arc.head, exact(arc.length)};
    all.push_back(x);
    if (os.arc_kind[a] == OuterArcKind::kOrdinary) ordinary.push_back(x);
  }
  for (Vertex s = 0; s < c.n; ++s) {
    const auto da = to::state_distances(s_count, all, st.native_inward[s]);
    const auto dor = to::state_distances(s_count, ordinary, st.native_inward[s]);
    std::vector<Exact> best_ord(c.n, kExactInf);
    std::vector<Exact> best_ord_all(c.n, kExactInf);
    std::vector<Exact> best_special(c.n, kExactInf);
    for (StateId z = 0; z < s_count; ++z) {
      const Vertex v = st.projection[z];
      if (da[z] < d[s][v]) return "(3): a state is below the physical distance of its vertex";
      if (z < os.num_ordinary_states) {
        best_ord[v] = std::min(best_ord[v], dor[z]);
        best_ord_all[v] = std::min(best_ord_all[v], da[z]);
      } else {
        best_special[v] = std::min(best_special[v], da[z]);
      }
    }
    for (Vertex v = 0; v < c.n; ++v) {
      if (best_ord[v] != d[s][v] || best_ord_all[v] != d[s][v]) {
        msg << "(3): from " << s << " the ordinary copies of " << v << " are at "
            << str(best_ord[v]) << " / " << str(best_ord_all[v]) << ", d = " << str(d[s][v]);
        return msg.str();
      }
      if (cov != nullptr && best_special[v] == d[s][v]) ++cov->special_minima;
    }
    if (cov != nullptr) ++cov->sources;
  }

  // (4): the macro-free block quotient is acyclic, with and without the special states, and
  // the reported block order is topological. Within-window arcs stay inside their block.
  std::vector<std::pair<std::uint32_t, std::uint32_t>> q_all;
  std::vector<std::pair<std::uint32_t, std::uint32_t>> q_ordinary;
  for (std::size_t a = 0; a < st.graph.arcs.size(); ++a) {
    const auto& arc = st.graph.arcs[a];
    const std::pair q{st.block[arc.tail], st.block[arc.head]};
    if (st.arc_kind[a] == RadialArcKind::kWithinWindow) {
      if (q.first != q.second) return "(4): a within-window arc leaves its block";
      continue;
    }
    if (st.arc_kind[a] == RadialArcKind::kMacro) continue;
    if (q.first == q.second) return "(4): a macro-free arc between blocks is a loop";
    q_all.push_back(q);
    if (os.arc_kind[a] == OuterArcKind::kOrdinary) q_ordinary.push_back(q);
  }
  if (!to::is_acyclic(st.num_blocks, q_all) || !to::is_acyclic(st.num_blocks, q_ordinary)) {
    return "(4): the macro-free block quotient has a cycle";
  }
  const auto& order = os.joins.block_order;
  if (order.size() != st.num_blocks) return "(4): block order of the wrong size";
  std::vector<std::uint32_t> rank(st.num_blocks, 0);
  for (std::uint32_t i = 0; i < order.size(); ++i) rank[order[i]] = i;
  for (const auto& [t, h] : q_all) {
    if (!(rank[t] < rank[h])) return "(4): the block order is not topological";
  }

  if (cov != nullptr) {
    ++cov->instances;
    if (c.od.pivots.size() >= 2) ++cov->multi_pivot;
  }
  return std::nullopt;
}

/// Lemma 8.1 on one case (b = 0 is the paper's outer b) with both route-name sources.
/// std::nullopt if it holds or the input is disconnected. The NameRoutes seed is a function of
/// the case, so shrinking stays deterministic.
template <class W>
std::optional<std::string> lemma81_violation(const sh::Case<W>& c, Coverage* cov) {
  if (!sh::connected(c.n, c.edges)) return std::nullopt;
  const std::size_t b =
      c.b == 0 ? sssp::paper::owner::outer_separator_size(c.n) : static_cast<std::size_t>(c.b);
  for (const auto names : {to::Names::kExactP1, to::Names::kNameRoutesPaper}) {
    const char* label = names == to::Names::kExactP1 ? "exact-P1 names: " : "NameRoutes names: ";
    try {
      const auto oc = build_case<W>(c.n, c.edges, b, names, 1000003 * c.n + c.b);
      if (auto v = check_case(oc, cov)) return label + *v;
    } catch (const std::exception& e) {
      return std::string(label) + "exception: " + e.what();
    }
  }
  return std::nullopt;
}

// Integer weights as W; for double the same values as quarter-integers (x / 4).
template <class W>
std::vector<W> scaled(const std::vector<std::uint64_t>& xs) {
  std::vector<W> out;
  for (const auto x : xs) {
    if constexpr (std::is_floating_point_v<W>) {
      out.push_back(static_cast<W>(x) / W{4});
    } else {
      out.push_back(static_cast<W>(x));
    }
  }
  return out;
}

template <class W>
void run_exhaustive(std::size_t n, const std::vector<W>& weights, Coverage& cov,
                    std::uint64_t& cases, std::uint64_t shards = 1, std::uint64_t shard = 0) {
  std::uint64_t graphs = 0;
  sssp::test::for_each_small_graph<W>(n, weights, [&](const std::vector<Edge<W>>& edges) {
    // Shard k of K takes the graphs whose enumeration index is k mod K, so the K shards of one
    // domain together cover every graph exactly once (and every b for each of them).
    const std::uint64_t index = graphs++;
    if (index % shards != shard || !sh::connected(n, edges)) return;
    for (std::size_t b = 0; b <= n + 1; ++b) {  // b = 0: the paper's outer b = L_N^64
      const sh::Case<W> c{n, edges, b};
      ++cases;
      if (const auto v = lemma81_violation(c, &cov)) {
        sh::Case<W> m = c;
        const auto r = sh::shrink_case(
            m, [](const sh::Case<W>& x) { return lemma81_violation<W>(x, nullptr); }, weights);
        FAIL("Lemma 8.1 fails on " << sh::describe(c) << " (b=0: paper's outer b): " << *v
                                   << "\n  minimal: " << sh::describe(m) << ": " << r.message);
      }
    }
  });
  CHECK(graphs == sssp::test::count_small_graphs(n, weights.size()));
}

void report(const Coverage& cov, std::uint64_t cases) {
  WARN("cases " << cases << ", instances " << cov.instances << ", multi-pivot " << cov.multi_pivot
                << ", deleted " << cov.deleted << " (interowner " << cov.deleted_interowner
                << "), surviving radial " << cov.survivors << " (near with ratio in (128, 256] "
                << cov.near_wide << ", far " << cov.far_edges << "), radial geodesics "
                << cov.segments << " (interowner " << cov.interowner_segments
                << ", peak >= 2 x endpoints " << cov.peaked_segments
                << ", max/min >= 16 with min > 0 " << cov.swinging_segments
                << "), largest peak / endpoint " << str(cov.worst_num) << "/" << str(cov.worst_den)
                << ", sources " << cov.sources << ", vertices also reached at a special state "
                << cov.special_minima);
}

/// The coverage every run must reach; each test adds the counters its domain is chosen for.
void require_coverage(const Coverage& cov) {
  CHECK(cov.instances > 0);
  CHECK(cov.multi_pivot > 0);
  CHECK(cov.survivors > 0);
  CHECK(cov.segments > 0);
  CHECK(cov.special_minima > 0);
}

/// Shard `shard` of `shards` of the exhaustive run on (n, weights): see run_exhaustive.
template <class W>
Coverage run_shard(std::size_t n, const std::vector<W>& weights, std::uint64_t shards,
                   std::uint64_t shard) {
  Coverage cov;
  std::uint64_t cases = 0;
  run_exhaustive<W>(n, weights, cov, cases, shards, shard);
  report(cov, cases);
  return cov;
}

}  // namespace

// The oracles of (2) must be able to fail: on these coordinate sequences (not from any graph)
// they report the planted violation. Boundaries are exact: 16 max(J_x, J_y) = M is a violation.
TEST_CASE("Lemma 8.1 (outer states): the segment and swing oracles reject planted violations",
          "[property][lemma81][outer_states]") {
  const auto v = [](const std::vector<Exact>& js) { return segment_violation(js, nullptr); };
  CHECK(v({3, 32, 1}) == std::nullopt);  // 48 > 32
  CHECK(v({2, 32, 1}).has_value());      // 32 = 32: both endpoints <= M / 16
  CHECK(v({0, 5, 0}).has_value());       // two pivots and a positive peak
  CHECK(v({0, 0}) == std::nullopt);      // M = 0: nothing to bound
  const auto in = v({1, 20, 0, 5});      // the segment claim holds, the inward prefix swings
  REQUIRE(in.has_value());
  CHECK(in.value_or("").find("inward prefix") != std::string::npos);
  const auto out = v({5, 0, 20, 1});  // the outward suffix swings
  REQUIRE(out.has_value());
  CHECK(out.value_or("").find("outward suffix") != std::string::npos);
  CHECK(v({1, 16, 0, 16}) == std::nullopt);  // exactly 16 is allowed by the swing bound
}

TEMPLATE_TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N <= 3 and every b",
                   "[property][lemma81][outer_states]", std::uint64_t, double) {
  using W = TestType;
  Coverage cov;
  std::uint64_t cases = 0;
  // {1, 2, 40, 200, 1500}: J ratios above 16 and 256 (several shells, far transfers, swings),
  // and near edges with a J ratio in (128, 256] (p-x 1, x-y 200: J_y / J_x = 201), which pin
  // the near test at K^2 = 256.
  for (std::size_t n = 1; n <= 3; ++n) {
    run_exhaustive<W>(n, scaled<W>({1, 2, 40, 200, 1500}), cov, cases);
  }
  report(cov, cases);
  require_coverage(cov);
  CHECK(cov.swinging_segments > 0);
  CHECK(cov.near_wide > 0);
  CHECK(cov.far_edges > 0);
}

// {2, 3, 6}: p-a 2, a-x 2, x-y 2, p-x 3 gives J_x = 3 < R_x = 4 and J_y = 5, so p-y 6 is deleted
// (6 > 0 + 5 + 0) although it is in the reduced graph (6 <= D_T(p, y) = 6). N = 4 is the
// smallest size with deletions; the double run of the same set is [slow].
TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 4 and deletions",
          "[property][lemma81][outer_states]") {
  using W = std::uint64_t;
  Coverage cov;
  std::uint64_t cases = 0;
  run_exhaustive<W>(4, {2, 3, 6}, cov, cases);
  report(cov, cases);
  require_coverage(cov);
  CHECK(cov.deleted > 0);
  CHECK(cov.deleted_interowner > 0);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.peaked_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 4 and deletions, double",
          "[property][lemma81][outer_states][slow]") {
  using W = double;
  Coverage cov;
  std::uint64_t cases = 0;
  run_exhaustive<W>(4, scaled<W>({2, 3, 6}), cov, cases);  // the regular uint64 set, as doubles
  report(cov, cases);
  require_coverage(cov);
  CHECK(cov.deleted > 0);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.peaked_segments > 0);
}

// [slow] runs are split into shards by the enumeration index of the graph (index mod K) so that
// every ctest entry stays below 150 s in debug; each shard runs every b, so it must reach the
// same coverage as the whole domain.
TEMPLATE_TEST_CASE(
    "Lemma 8.1 (outer states) on every connected graph with N = 4, {1, 2, 40, 1500}, shard 1 of 3",
    "[property][lemma81][outer_states][slow]", std::uint64_t, double) {
  const auto cov = run_shard<TestType>(4, scaled<TestType>({1, 2, 40, 1500}), 3, 0);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEMPLATE_TEST_CASE(
    "Lemma 8.1 (outer states) on every connected graph with N = 4, {1, 2, 40, 1500}, shard 2 of 3",
    "[property][lemma81][outer_states][slow]", std::uint64_t, double) {
  const auto cov = run_shard<TestType>(4, scaled<TestType>({1, 2, 40, 1500}), 3, 1);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEMPLATE_TEST_CASE(
    "Lemma 8.1 (outer states) on every connected graph with N = 4, {1, 2, 40, 1500}, shard 3 of 3",
    "[property][lemma81][outer_states][slow]", std::uint64_t, double) {
  const auto cov = run_shard<TestType>(4, scaled<TestType>({1, 2, 40, 1500}), 3, 2);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEMPLATE_TEST_CASE(
    "Lemma 8.1 (outer states) on every connected graph with N = 4, {2, 3, 6, 100}, shard 1 of 3",
    "[property][lemma81][outer_states][slow]", std::uint64_t, double) {
  const auto cov = run_shard<TestType>(4, scaled<TestType>({2, 3, 6, 100}), 3, 0);
  require_coverage(cov);
  CHECK(cov.deleted > 0);
  CHECK(cov.deleted_interowner > 0);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.peaked_segments > 0);
}

TEMPLATE_TEST_CASE(
    "Lemma 8.1 (outer states) on every connected graph with N = 4, {2, 3, 6, 100}, shard 2 of 3",
    "[property][lemma81][outer_states][slow]", std::uint64_t, double) {
  const auto cov = run_shard<TestType>(4, scaled<TestType>({2, 3, 6, 100}), 3, 1);
  require_coverage(cov);
  CHECK(cov.deleted > 0);
  CHECK(cov.deleted_interowner > 0);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.peaked_segments > 0);
}

TEMPLATE_TEST_CASE(
    "Lemma 8.1 (outer states) on every connected graph with N = 4, {2, 3, 6, 100}, shard 3 of 3",
    "[property][lemma81][outer_states][slow]", std::uint64_t, double) {
  const auto cov = run_shard<TestType>(4, scaled<TestType>({2, 3, 6, 100}), 3, 2);
  require_coverage(cov);
  CHECK(cov.deleted > 0);
  CHECK(cov.deleted_interowner > 0);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.peaked_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 5, shard 1 of 8",
          "[property][lemma81][outer_states][slow]") {
  const auto cov = run_shard<std::uint64_t>(5, {1, 40}, 8, 0);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 5, shard 2 of 8",
          "[property][lemma81][outer_states][slow]") {
  const auto cov = run_shard<std::uint64_t>(5, {1, 40}, 8, 1);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 5, shard 3 of 8",
          "[property][lemma81][outer_states][slow]") {
  const auto cov = run_shard<std::uint64_t>(5, {1, 40}, 8, 2);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 5, shard 4 of 8",
          "[property][lemma81][outer_states][slow]") {
  const auto cov = run_shard<std::uint64_t>(5, {1, 40}, 8, 3);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 5, shard 5 of 8",
          "[property][lemma81][outer_states][slow]") {
  const auto cov = run_shard<std::uint64_t>(5, {1, 40}, 8, 4);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 5, shard 6 of 8",
          "[property][lemma81][outer_states][slow]") {
  const auto cov = run_shard<std::uint64_t>(5, {1, 40}, 8, 5);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 5, shard 7 of 8",
          "[property][lemma81][outer_states][slow]") {
  const auto cov = run_shard<std::uint64_t>(5, {1, 40}, 8, 6);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEST_CASE("Lemma 8.1 (outer states) on every connected graph with N = 5, shard 8 of 8",
          "[property][lemma81][outer_states][slow]") {
  const auto cov = run_shard<std::uint64_t>(5, {1, 40}, 8, 7);
  require_coverage(cov);
  CHECK(cov.interowner_segments > 0);
  CHECK(cov.swinging_segments > 0);
}

TEMPLATE_TEST_CASE("Lemma 8.1 (outer states) on seeded random graphs with shrinking",
                   "[property][lemma81][outer_states]", std::uint64_t, double) {
  using W = TestType;
  // Light trees (1..3) with chords of 2..6 and multi-scale weights: chords shorten J below R
  // (deletions), the heavy weights give swings and far transfers.
  const auto weights = scaled<W>({1, 2, 3, 4, 5, 6, 40, 300, 1500});
  const auto generate = [&](std::uint64_t seed) {
    sssp::test::SplitMix64 rng(seed);
    sh::Case<W> c;
    c.n = 5 + rng.below(4);
    c.b = rng.below(4);  // 0: the paper's outer b
    std::set<std::pair<Vertex, Vertex>> used;
    const auto add = [&](Vertex u, Vertex v, std::size_t lo, std::size_t hi) {
      if (u == v || !used.insert({std::min(u, v), std::max(u, v)}).second) return;
      c.edges.push_back({u, v, weights[rng.between(lo, hi)]});
    };
    for (Vertex v = 1; v < c.n; ++v) add(static_cast<Vertex>(rng.below(v)), v, 0, 2);
    const std::size_t extra = rng.below(2 * c.n);
    for (std::size_t i = 0; i < extra; ++i) {
      add(static_cast<Vertex>(rng.below(c.n)), static_cast<Vertex>(rng.below(c.n)), 1,
          weights.size() - 1);
    }
    return c;
  };
  Coverage cov;
  const auto out = sh::run_seeded<W>(
      1, 200, generate, [&](const sh::Case<W>& c) { return lemma81_violation(c, &cov); }, weights);
  INFO(out.report());
  CHECK_FALSE(out.failing_seed.has_value());
  CHECK(out.cases == 200);
  report(cov, out.cases);
  require_coverage(cov);
  CHECK(cov.deleted > 0);
  CHECK(cov.interowner_segments > 0);
}
