// Lemma 8.3 (Sec 8.1, txt l.2053) of arXiv 2611.34911v1, exhaustively on small graphs
// [P4-PROPERTY-OUTER].
//
// Statement: augment the outer radial state representation by the directed owner-tree states
// (l.1984-1998). For every W > 0, the block MST edges, the state-to-owner joins at theta and the
// corridor edges of weight <= W describe exactly the state components strongly connected by arcs
// of length <= W; with joins and arcs strictly below W, the strict-threshold components.
//
// Already covered elsewhere (not repeated here): test_outer_states_property.cpp checks the same
// equality with Tarjan's SCCs on seeded families, long owner paths and the hand-built
// three-pivot corridor, and I0 / O0 / I* / O* against brute force (Lemma 8.2).
// New here:
//   * every connected simple graph, for every separator size b in 1 .. N + 1 and the paper's
//     outer b = L_N^64 (encoded as b = 0 in the case description), each with exact P = 1 route
//     names and with NameRoutes: N <= 3 with {1, 2, 1500} and N = 4 with {1, 1500}; [slow]
//     adds N = 4 with {1, 2, 1500} and {1, 2, 20, 1500}, and N = 5 with {1, 1500};
//   * every W > 0: the partitions are step functions of W that change only at arc or join
//     weights, so the inclusive and strict partitions at every positive arc / join weight, plus
//     one W above all of them, cover every W > 0 (for 0 < W < the least positive weight, "<= W"
//     equals "< least positive weight");
//   * the SCCs come from a bit-matrix transitive closure (Warshall), the join components from a
//     union-find, both written here;
//   * the "description" of the lemma is checked as well, not only its components: every library
//     join is a within-window arc at its length (and the block MST joins form a minimum spanning
//     forest of the within-window arcs, compared with Kruskal), an owner join of a state z at
//     theta(z) to the auxiliary vertex of z's owner (theta from a fixpoint over the definition,
//     l.1110-1117, with the owner-tree arcs admissible), or a corridor of T_A at its weight;
//   * the lemma is also checked on reference joins rebuilt from that description (every
//     within-window arc, theta by the fixpoint, the corridors), independent of compute_joins;
//   * seeded random graphs on 5..8 vertices through the shrinking driver (shrink_support.hpp): a
//     failure is reported with its seed and a 1-minimal edge list.
//
// Limits of these domains (printed, not required): no radial edge is deleted at these sizes,
// and no threshold occurs at which v_in / v_out change the SCCs of the ordinary states (counter
// "thresholds where v_in / v_out change ordinary SCCs"); the input on which they do is the
// hand-built three-pivot corridor of test_outer_states_property.cpp.
//
// The precondition of the outer construction (connected, positive weights, simple graph: Alg 8
// l.5 keeps one lightest edge per pair before l.8) is met by skipping disconnected graphs.

#include <algorithm>
#include <catch2/catch_template_test_macros.hpp>
#include <catch2/catch_test_macros.hpp>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <map>
#include <optional>
#include <set>
#include <sstream>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

#include "paper/local/radial_states.hpp"
#include "paper/local/threshold_joins.hpp"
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
using sssp::Vertex;
using sssp::paper::JoinKind;
using sssp::paper::RadialArcKind;
using sssp::paper::outer::build_outer_states;
using sssp::paper::outer::OuterStates;
namespace sh = sssp::test::shrink;
namespace to = sssp::test::outer;

namespace {

template <class W>
constexpr W kInf = sssp::WeightTraits<W>::infinity();

struct Coverage {
  std::uint64_t instances = 0;
  std::uint64_t thresholds = 0;
  std::uint64_t multi_pivot = 0;       // instances with >= 2 pivots
  std::uint64_t deleted_edges = 0;     // radial edges deleted by l.1967
  std::uint64_t macro_sccs = 0;        // threshold SCCs containing a macro arc
  std::uint64_t nontrivial_sccs = 0;   // threshold SCCs with >= 2 states
  std::uint64_t special_sccs = 0;      // threshold SCCs with >= 2 states and a special state
  std::uint64_t multi_block_sccs = 0;  // threshold SCCs spanning >= 2 blocks
  std::uint64_t strict_differs = 0;    // thresholds where the <= W and < W partitions differ
  std::uint64_t corridor_joins = 0;
  std::uint64_t block_mst_joins = 0;
  std::uint64_t owner_joins_special = 0;  // owner joins of special states
  std::uint64_t far_transfers = 0;
  std::uint64_t special_needed = 0;  // thresholds where v_in / v_out change ordinary SCCs
};

/// Partition labels of the first `s` states: SCCs of the given arcs, by a transitive closure on
/// bit rows (s <= 64).
std::vector<int> scc_by_closure(std::size_t s,
                                const std::vector<std::pair<std::uint32_t, std::uint32_t>>& arcs) {
  std::vector<std::uint64_t> reach(s, 0);
  for (std::size_t x = 0; x < s; ++x) reach[x] = std::uint64_t{1} << x;
  for (const auto& [t, h] : arcs) reach[t] |= std::uint64_t{1} << h;
  for (std::size_t k = 0; k < s; ++k) {
    for (std::size_t i = 0; i < s; ++i) {
      if (((reach[i] >> k) & 1U) != 0) reach[i] |= reach[k];
    }
  }
  std::vector<int> label(s, -1);
  int next = 0;
  for (std::size_t x = 0; x < s; ++x) {
    if (label[x] >= 0) continue;
    for (std::size_t y = x; y < s; ++y) {
      if (((reach[x] >> y) & 1U) != 0 && ((reach[y] >> x) & 1U) != 0) label[y] = next;
    }
    ++next;
  }
  return label;
}

struct Dsu {
  std::vector<std::size_t> p;
  explicit Dsu(std::size_t n) : p(n) {
    for (std::size_t i = 0; i < n; ++i) p[i] = i;
  }
  std::size_t find(std::size_t x) {
    while (p[x] != x) x = p[x] = p[p[x]];
    return x;
  }
  bool unite(std::size_t a, std::size_t b) {
    a = find(a);
    b = find(b);
    if (a == b) return false;
    p[a] = b;
    return true;
  }
};

template <class W>
struct Join {
  std::size_t a;
  std::size_t b;
  W weight;
};

/// Union-find labels of join vertices 0..nj-1 over the joins accepted by `keep`, restricted to
/// the first `s` (the states).
template <class W, class Keep>
std::vector<std::size_t> join_labels(std::size_t nj, std::size_t s,
                                     const std::vector<Join<W>>& joins, Keep keep) {
  Dsu d(nj);
  for (const auto& j : joins) {
    if (keep(j.weight)) d.unite(j.a, j.b);
  }
  std::vector<std::size_t> out(s);
  for (std::size_t x = 0; x < s; ++x) out[x] = d.find(x);
  return out;
}

template <class A, class B>
bool same_partition(const std::vector<A>& a, const std::vector<B>& b) {
  if (a.size() != b.size()) return false;
  for (std::size_t i = 0; i < a.size(); ++i) {
    for (std::size_t j = i + 1; j < a.size(); ++j) {
      if ((a[i] == a[j]) != (b[i] == b[j])) return false;
    }
  }
  return true;
}

/// theta(z) = max(I*(z), O*(z)) from the definition (Sec 5.3 l.1115-1116, used by Sec 8.1
/// l.1999): I* is the least, over macro arcs x -> y and admissible walks (every arc kind except
/// macro, the owner-tree arcs included) from y to z, of the largest length on the macro arc and
/// the walk; O* likewise from z to a macro tail. Bellman-Ford style fixpoint.
template <class W, class C>
std::vector<W> theta_reference(const sssp::paper::RadialStateGraph<W, C>& rs) {
  const std::size_t s = rs.num_states();
  std::vector<W> in(s, kInf<W>);
  std::vector<W> out(s, kInf<W>);
  const auto& arcs = rs.graph.arcs;
  for (std::size_t a = 0; a < arcs.size(); ++a) {
    if (rs.arc_kind[a] != RadialArcKind::kMacro) continue;
    in[arcs[a].head] = std::min(in[arcs[a].head], arcs[a].length);
    out[arcs[a].tail] = std::min(out[arcs[a].tail], arcs[a].length);
  }
  for (bool changed = true; changed;) {
    changed = false;
    for (std::size_t a = 0; a < arcs.size(); ++a) {
      if (rs.arc_kind[a] == RadialArcKind::kMacro) continue;
      const auto& arc = arcs[a];
      if (in[arc.tail] != kInf<W>) {
        const W v = std::max(in[arc.tail], arc.length);
        if (v < in[arc.head]) {
          in[arc.head] = v;
          changed = true;
        }
      }
      if (out[arc.head] != kInf<W>) {
        const W v = std::max(out[arc.head], arc.length);
        if (v < out[arc.tail]) {
          out[arc.tail] = v;
          changed = true;
        }
      }
    }
  }
  std::vector<W> theta(s);
  for (std::size_t z = 0; z < s; ++z) theta[z] = std::max(in[z], out[z]);
  return theta;
}

/// The library's join records, checked against the description of Lemma 8.3: block MST joins
/// are within-window arcs at their lengths and form a minimum spanning forest of them, owner
/// joins are at theta to the owner's auxiliary vertex (one per state with finite theta), and the
/// corridor joins are the corridors of T_A. Returns a message on the first mismatch.
template <class W>
std::optional<std::string> description_violation(const to::OuterCase<W>& c,
                                                 const OuterStates<W>& os,
                                                 const std::vector<W>& theta, Coverage* cov) {
  const auto& st = os.states;
  const auto& jn = os.joins;
  const auto& arcs = st.graph.arcs;
  const std::size_t s = st.num_states();
  const std::size_t np = c.od.pivots.size();
  if (jn.num_states != s || jn.num_pivots != np) return "join vertex counts differ";
  std::vector<std::uint32_t> owner_joins(s, 0);
  std::vector<std::uint32_t> corridor_joins(c.od.corridors.size(), 0);
  Dsu forest(s);
  to::Exact forest_weight = 0;
  std::size_t forest_edges = 0;
  for (const auto& j : jn.joins) {
    if (j.a >= s + np || j.b >= s + np) return "join endpoint out of range";
    switch (j.kind) {
      case JoinKind::kBlockMst: {
        if (j.ref >= arcs.size() || st.arc_kind[j.ref] != RadialArcKind::kWithinWindow) {
          return "block MST join that is not a within-window arc";
        }
        const auto& arc = arcs[j.ref];
        const bool ends =
            (arc.tail == j.a && arc.head == j.b) || (arc.tail == j.b && arc.head == j.a);
        if (!ends || !(arc.length == j.weight) || st.block[j.a] != st.block[j.b]) {
          return "block MST join differs from its arc";
        }
        if (!forest.unite(j.a, j.b)) return "block MST joins close a cycle";
        forest_weight += to::exact(j.weight);
        ++forest_edges;
        if (cov != nullptr) ++cov->block_mst_joins;
        break;
      }
      case JoinKind::kOwner: {
        if (j.a >= s) return "owner join without a state endpoint";
        const auto z = j.a;
        if (j.b != s + c.od.owner[st.projection[z]]) return "owner join to a foreign pivot";
        if (theta[z] == kInf<W> || !(j.weight == theta[z])) return "owner join not at theta";
        ++owner_joins[z];
        if (cov != nullptr && os.is_special(z)) ++cov->owner_joins_special;
        break;
      }
      case JoinKind::kCorridor: {
        if (j.ref >= c.od.corridors.size()) return "corridor join out of range";
        const auto& cor = c.od.corridors[j.ref];
        const bool ends = (j.a == s + cor.lower && j.b == s + cor.upper) ||
                          (j.a == s + cor.upper && j.b == s + cor.lower);
        if (!ends || !(j.weight == cor.weight)) return "corridor join differs from T_A";
        ++corridor_joins[j.ref];
        if (cov != nullptr) ++cov->corridor_joins;
        break;
      }
    }
  }
  for (std::size_t z = 0; z < s; ++z) {
    if (owner_joins[z] != (theta[z] == kInf<W> ? 0U : 1U)) {
      std::ostringstream m;
      m << "state " << z << " has " << owner_joins[z] << " owner joins, theta "
        << (theta[z] == kInf<W> ? "infinite" : "finite");
      return m.str();
    }
  }
  for (const auto k : corridor_joins) {
    if (k != 1) return "a corridor of T_A is not joined exactly once";
  }
  // Kruskal on the within-window arcs: a minimum spanning forest with the same components and
  // the same total weight (Lemma 3.5 block MSTs; the arcs come in both orientations).
  std::vector<std::pair<W, std::size_t>> ww;
  for (std::size_t a = 0; a < arcs.size(); ++a) {
    if (st.arc_kind[a] == RadialArcKind::kWithinWindow) ww.emplace_back(arcs[a].length, a);
  }
  std::ranges::sort(ww);
  Dsu kr(s);
  to::Exact kr_weight = 0;
  std::size_t kr_edges = 0;
  for (const auto& [w, a] : ww) {
    if (kr.unite(arcs[a].tail, arcs[a].head)) {
      kr_weight += to::exact(w);
      ++kr_edges;
    }
  }
  if (kr_edges != forest_edges || kr_weight != forest_weight) {
    return "block MST joins are not a minimum spanning forest of the within-window arcs";
  }
  return std::nullopt;
}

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

/// Checks Lemma 8.3 on one built case. Returns a message on the first violation.
template <class W>
std::optional<std::string> check_case(const to::OuterCase<W>& c, Coverage* cov) {
  const auto os = build_outer_states(c.g, c.od, c.cls, c.aux, c.jr.scaled_distance);
  const auto& st = os.states;
  const auto& arcs = st.graph.arcs;
  const std::size_t s = st.num_states();
  const std::size_t np = c.od.pivots.size();
  const std::size_t nj = s + np;
  if (s > 64) return "more than 64 states: the closure oracle needs S <= 64";

  const auto theta = theta_reference(st);
  if (auto v = description_violation(c, os, theta, cov)) return v;

  std::vector<Join<W>> lib;
  lib.reserve(os.joins.joins.size());
  for (const auto& r : os.joins.joins) lib.push_back({r.a, r.b, r.weight});
  std::vector<Join<W>> ref;
  for (std::size_t a = 0; a < arcs.size(); ++a) {
    if (st.arc_kind[a] == RadialArcKind::kWithinWindow) {
      ref.push_back({arcs[a].tail, arcs[a].head, arcs[a].length});
    }
  }
  for (std::size_t z = 0; z < s; ++z) {
    if (theta[z] != kInf<W>) ref.push_back({z, s + c.od.owner[st.projection[z]], theta[z]});
  }
  for (const auto& cor : c.od.corridors) ref.push_back({s + cor.lower, s + cor.upper, cor.weight});

  // Every W at which a partition can change, and one above all of them.
  std::set<W> values;
  for (const auto& a : arcs) {
    if (W{0} < a.length) values.insert(a.length);
  }
  for (const auto& j : lib) values.insert(j.weight);
  for (const auto& j : ref) values.insert(j.weight);
  values.erase(kInf<W>);
  values.erase(W{0});
  W top{1};
  for (const W w : values) top = std::max(top, w);
  values.insert(top + top);

  if (cov != nullptr) {
    ++cov->instances;
    if (np >= 2) ++cov->multi_pivot;
    cov->deleted_edges += os.num_deleted;
    for (const auto k : st.arc_kind) cov->far_transfers += k == RadialArcKind::kFarTransfer ? 1 : 0;
  }
  for (const W w : values) {
    for (const bool strict : {false, true}) {
      const auto keep = [w, strict](W x) { return strict ? x < w : !(w < x); };
      std::vector<std::pair<std::uint32_t, std::uint32_t>> sel;
      std::vector<std::pair<std::uint32_t, std::uint32_t>> sel_ordinary;
      for (std::size_t a = 0; a < arcs.size(); ++a) {
        if (!keep(arcs[a].length)) continue;
        sel.emplace_back(arcs[a].tail, arcs[a].head);
        if (a < os.num_ordinary_arcs) sel_ordinary.emplace_back(arcs[a].tail, arcs[a].head);
      }
      const auto scc = scc_by_closure(s, sel);
      const struct {
        const char* name;
        const std::vector<Join<W>>* joins;
      } sources[] = {{"library joins", &lib}, {"reference joins", &ref}};
      for (const auto& src : sources) {
        if (!same_partition(scc, join_labels(nj, s, *src.joins, keep))) {
          std::ostringstream m;
          m.precision(17);
          m << src.name << ": components differ from the SCCs at W = " << w
            << (strict ? " (< W)" : " (<= W)") << ", states " << s << ", pivots " << np;
          return m.str();
        }
      }
      if (cov == nullptr) continue;
      ++cov->thresholds;
      std::map<int, std::vector<sssp::paper::StateId>> members;
      for (sssp::paper::StateId z = 0; z < s; ++z) members[scc[z]].push_back(z);
      for (const auto& [l, zs] : members) {
        if (zs.size() < 2) continue;
        ++cov->nontrivial_sccs;
        bool special = false;
        bool multi = false;
        for (const auto z : zs) {
          special = special || os.is_special(z);
          multi = multi || st.block[z] != st.block[zs.front()];
        }
        cov->special_sccs += special ? 1 : 0;
        cov->multi_block_sccs += multi ? 1 : 0;
      }
      std::set<int> with_macro;
      for (std::size_t a = 0; a < arcs.size(); ++a) {
        if (st.arc_kind[a] == RadialArcKind::kMacro && keep(arcs[a].length) &&
            scc[arcs[a].tail] == scc[arcs[a].head]) {
          with_macro.insert(scc[arcs[a].tail]);
        }
      }
      cov->macro_sccs += with_macro.size();
      if (!strict) {
        const auto lt = [w](W x) { return x < w; };
        if (!same_partition(scc, join_labels(nj, s, lib, lt))) ++cov->strict_differs;
      }
      const auto scc_ordinary = scc_by_closure(os.num_ordinary_states, sel_ordinary);
      const std::vector<int> restricted(
          scc.begin(), scc.begin() + static_cast<std::ptrdiff_t>(os.num_ordinary_states));
      if (!same_partition(scc_ordinary, restricted)) ++cov->special_needed;
    }
  }
  return std::nullopt;
}

/// Lemma 8.3 on one case (n, edges, b; b = 0 is the paper's outer b) with both route-name
/// sources. std::nullopt if it holds or the input is outside the precondition (disconnected).
/// The NameRoutes seed is a function of the case, so shrinking stays deterministic.
template <class W>
std::optional<std::string> lemma83_violation(const sh::Case<W>& c, Coverage* cov) {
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

// Integer weights as W; for double the same values as quarter-integers (x / 4), so that every
// sum and comparison is exact (Q-55 plan A) and the weight pattern is the same.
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
      if (const auto v = lemma83_violation(c, &cov)) {
        sh::Case<W> m = c;
        const auto r = sh::shrink_case(
            m, [](const sh::Case<W>& x) { return lemma83_violation<W>(x, nullptr); }, weights);
        FAIL("Lemma 8.3 fails on " << sh::describe(c) << " (b=0: paper's outer b): " << *v
                                   << "\n  minimal: " << sh::describe(m) << ": " << r.message);
      }
    }
  });
  CHECK(graphs == sssp::test::count_small_graphs(n, weights.size()));
}

void report(const Coverage& cov, std::uint64_t cases) {
  WARN("cases " << cases << ", instances " << cov.instances << ", thresholds " << cov.thresholds
                << ", multi-pivot " << cov.multi_pivot << ", deleted radial edges "
                << cov.deleted_edges << ", macro SCCs " << cov.macro_sccs << ", nontrivial SCCs "
                << cov.nontrivial_sccs << ", SCCs with a special state " << cov.special_sccs
                << ", multi-block SCCs " << cov.multi_block_sccs << ", strict != inclusive "
                << cov.strict_differs << ", block MST / owner (special) / corridor joins "
                << cov.block_mst_joins << " / " << cov.owner_joins_special << " / "
                << cov.corridor_joins << ", far transfers " << cov.far_transfers
                << ", thresholds where v_in / v_out change ordinary SCCs " << cov.special_needed);
}

void require_coverage(const Coverage& cov) {
  CHECK(cov.multi_pivot > 0);
  CHECK(cov.macro_sccs > 0);
  CHECK(cov.nontrivial_sccs > 0);
  CHECK(cov.special_sccs > 0);
  CHECK(cov.multi_block_sccs > 0);
  CHECK(cov.strict_differs > 0);
  CHECK(cov.block_mst_joins > 0);
  CHECK(cov.owner_joins_special > 0);
  CHECK(cov.corridor_joins > 0);
  CHECK(cov.far_transfers > 0);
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

TEMPLATE_TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N <= 4 and every b",
                   "[property][lemma83][outer_states]", std::uint64_t, double) {
  using W = TestType;
  // 1 and 2 give ties and two thresholds; 1500 lies beyond K^2 = 256 times 1 and 2, so there
  // are several shells of K = 16 and far transfers. N = 4 with three weights is [slow].
  Coverage cov;
  std::uint64_t cases = 0;
  for (std::size_t n = 1; n <= 3; ++n) run_exhaustive<W>(n, scaled<W>({1, 2, 1500}), cov, cases);
  run_exhaustive<W>(4, scaled<W>({1, 1500}), cov, cases);
  report(cov, cases);
  require_coverage(cov);
}

TEMPLATE_TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 4, {1, 2, 1500}",
                   "[property][lemma83][outer_states][slow]", std::uint64_t, double) {
  using W = TestType;
  Coverage cov;
  std::uint64_t cases = 0;
  run_exhaustive<W>(4, scaled<W>({1, 2, 1500}), cov, cases);
  report(cov, cases);
  require_coverage(cov);
}

// [slow] runs are split into shards by the enumeration index of the graph (index mod K) so that
// every ctest entry stays below 150 s in debug; each shard runs every b, so it must reach the
// same coverage as the whole domain.
TEMPLATE_TEST_CASE(
    "Lemma 8.3 (outer states) on every connected graph with N = 4, {1, 2, 20, 1500}, shard 1 of 3",
    "[property][lemma83][outer_states][slow]", std::uint64_t, double) {
  require_coverage(run_shard<TestType>(4, scaled<TestType>({1, 2, 20, 1500}), 3, 0));
}

TEMPLATE_TEST_CASE(
    "Lemma 8.3 (outer states) on every connected graph with N = 4, {1, 2, 20, 1500}, shard 2 of 3",
    "[property][lemma83][outer_states][slow]", std::uint64_t, double) {
  require_coverage(run_shard<TestType>(4, scaled<TestType>({1, 2, 20, 1500}), 3, 1));
}

TEMPLATE_TEST_CASE(
    "Lemma 8.3 (outer states) on every connected graph with N = 4, {1, 2, 20, 1500}, shard 3 of 3",
    "[property][lemma83][outer_states][slow]", std::uint64_t, double) {
  require_coverage(run_shard<TestType>(4, scaled<TestType>({1, 2, 20, 1500}), 3, 2));
}

TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 5, shard 1 of 8",
          "[property][lemma83][outer_states][slow]") {
  require_coverage(run_shard<std::uint64_t>(5, {1, 1500}, 8, 0));
}

TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 5, shard 2 of 8",
          "[property][lemma83][outer_states][slow]") {
  require_coverage(run_shard<std::uint64_t>(5, {1, 1500}, 8, 1));
}

TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 5, shard 3 of 8",
          "[property][lemma83][outer_states][slow]") {
  require_coverage(run_shard<std::uint64_t>(5, {1, 1500}, 8, 2));
}

TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 5, shard 4 of 8",
          "[property][lemma83][outer_states][slow]") {
  require_coverage(run_shard<std::uint64_t>(5, {1, 1500}, 8, 3));
}

TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 5, shard 5 of 8",
          "[property][lemma83][outer_states][slow]") {
  require_coverage(run_shard<std::uint64_t>(5, {1, 1500}, 8, 4));
}

TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 5, shard 6 of 8",
          "[property][lemma83][outer_states][slow]") {
  require_coverage(run_shard<std::uint64_t>(5, {1, 1500}, 8, 5));
}

TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 5, shard 7 of 8",
          "[property][lemma83][outer_states][slow]") {
  require_coverage(run_shard<std::uint64_t>(5, {1, 1500}, 8, 6));
}

TEST_CASE("Lemma 8.3 (outer states) on every connected graph with N = 5, shard 8 of 8",
          "[property][lemma83][outer_states][slow]") {
  require_coverage(run_shard<std::uint64_t>(5, {1, 1500}, 8, 7));
}

TEMPLATE_TEST_CASE("Lemma 8.3 (outer states) on seeded random graphs with shrinking",
                   "[property][lemma83][outer_states]", std::uint64_t, double) {
  using W = TestType;
  const auto weights = scaled<W>({1, 2, 3, 5, 17, 40, 300, 1500, 90000});
  const auto generate = [&](std::uint64_t seed) {
    sssp::test::SplitMix64 rng(seed);
    sh::Case<W> c;
    c.n = 5 + rng.below(4);
    c.b = rng.below(4);  // 0: the paper's outer b
    std::set<std::pair<Vertex, Vertex>> used;
    const auto add = [&](Vertex u, Vertex v) {
      if (u == v || !used.insert({std::min(u, v), std::max(u, v)}).second) return;
      c.edges.push_back({u, v, weights[rng.below(weights.size())]});
    };
    for (Vertex v = 1; v < c.n; ++v) add(static_cast<Vertex>(rng.below(v)), v);  // connected
    const std::size_t extra = rng.below(2 * c.n);
    for (std::size_t i = 0; i < extra; ++i) {
      add(static_cast<Vertex>(rng.below(c.n)), static_cast<Vertex>(rng.below(c.n)));
    }
    return c;
  };
  Coverage cov;
  const auto out = sh::run_seeded<W>(
      1, 200, generate, [&](const sh::Case<W>& c) { return lemma83_violation(c, &cov); }, weights);
  INFO(out.report());
  CHECK_FALSE(out.failing_seed.has_value());
  CHECK(out.cases == 200);
  report(cov, out.cases);
  require_coverage(cov);
}
