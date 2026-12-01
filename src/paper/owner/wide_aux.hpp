#pragma once
// Recover tree distances before scaling; a saturated narrow R is not an exact value.

#include <algorithm>
#include <stdexcept>
#include <utility>
#include <vector>

#include "paper/local/saturating.hpp"
#include "paper/model/scaled_key.hpp"
#include "paper/owner/aux_metric.hpp"

namespace sssp::paper::owner {

template <class W>
AuxGraph<CalendarKey<W>> promote_aux(const AuxGraph<W>& aux,
                                     [[maybe_unused]] Diagnostics* diag = nullptr) {
  static_assert(sssp::detail::is_unsigned_integer_v<W>);
  using Key = CalendarKey<W>;
  static_assert(sizeof(W) <= sizeof(std::uint64_t));
  const std::size_t n = aux.num_vertices();
  if (n == 0 || aux.graph.num_vertices() != n || aux.tree_parent.size() != n ||
      aux.tree_parent_edge.size() != n || aux.tree_order.size() != n || aux.radius.size() != n ||
      aux.owner_distance.size() != n || aux.tree_order.front() != kAuxRoot) {
    throw std::invalid_argument("wide auxiliary graph: inconsistent sizes or root order");
  }
  AuxGraph<Key> out;
  out.hop_bound = aux.hop_bound;
  std::vector<Edge<Key>> edges;
  edges.reserve(aux.graph.num_edges());
  for (const auto& edge : aux.graph.edges()) edges.push_back({edge.u, edge.v, Key{edge.weight}});
  out.graph = CsrGraph<Key>::from_edges(n, std::move(edges));
  out.input_edge = aux.input_edge;
  out.aux_edge = aux.aux_edge;
  out.aux_vertex = aux.aux_vertex;
  out.input_vertex = aux.input_vertex;
  out.tree_edges = aux.tree_edges;
  out.tree_parent = aux.tree_parent;
  out.tree_parent_edge = aux.tree_parent_edge;
  out.tree_order = aux.tree_order;
  out.radius.assign(n, Key{0});
  out.owner_distance.assign(n, Key{0});
  std::vector<std::uint8_t> seen(n, 0);
  for (const Vertex v : out.tree_order) {
    if (v >= n || seen[v] != 0) {
      throw std::invalid_argument("wide auxiliary graph: invalid tree order");
    }
    if (v == kAuxRoot) {
      if (out.tree_parent[v] != kNoVertex || out.tree_parent_edge[v] != kNoEdge) {
        throw std::invalid_argument("wide auxiliary graph: root has a parent");
      }
    } else {
      const Vertex parent = out.tree_parent[v];
      const EdgeId edge_id = out.tree_parent_edge[v];
      if (parent >= n || seen[parent] == 0 || edge_id >= out.graph.num_edges()) {
        throw std::invalid_argument("wide auxiliary graph: invalid tree parent");
      }
      const auto& edge = out.graph.edge(edge_id);
      if (!((edge.u == parent && edge.v == v) || (edge.v == parent && edge.u == v))) {
        throw std::invalid_argument("wide auxiliary graph: parent edge endpoints differ");
      }
      out.radius[v] = std::max(out.radius[parent], edge.weight);
      out.owner_distance[v] = sat::add(out.owner_distance[parent], edge.weight);
      SSSP_COUNT(if (diag != nullptr) {
        ++diag->ops.additions;
        ++diag->ops.comparisons;
      });
    }
    const Key old_infinity = Key{WeightTraits<W>::infinity()};
    if (Key{aux.radius[v]} != out.radius[v] ||
        Key{aux.owner_distance[v]} != std::min(old_infinity, out.owner_distance[v])) {
      throw std::invalid_argument(
          "wide auxiliary graph: supplied radius or distance differs from T'");
    }
    seen[v] = 1;
  }
  return out;
}

}  // namespace sssp::paper::owner
