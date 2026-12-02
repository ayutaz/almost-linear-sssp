// P8 D-31: Sec. 8.2 separate-grid classification must search only the local
// radius/distance window.  The reference below deliberately retains the old
// full-table upper_bound for exact semantic comparison; it is not a benchmark.

#include <algorithm>
#include <bit>
#include <catch2/catch_template_test_macros.hpp>
#include <catch2/catch_test_macros.hpp>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iterator>
#include <limits>
#include <string>
#include <utility>
#include <vector>

#include "paper/outer/scales.hpp"
#include "sssp/result.hpp"
#include "unit/paper/outer/outer_scales_test_support.hpp"

using sssp::Diagnostics;
using sssp::Edge;
using sssp::Vertex;
using sssp::WeightTraits;
using sssp::paper::outer::OuterEventGrid;
namespace to = sssp::test::outer;

namespace {

constexpr const char* kSearchComparisons = "outer_scales.separate_search_comparisons";
constexpr const char* kSearchCandidates = "outer_scales.separate_search_candidates";
constexpr std::size_t kCalendarScaleOffset = 7;
constexpr std::size_t kK16SentinelDoublings = 10;  // ceil(log2(4 * 16^2))

struct ReferenceEvent {
  std::size_t index = 0;
  std::uint64_t candidate_count = 0;
};

std::uint64_t counter_or_zero(const Diagnostics& diag, const char* key) {
  const auto it = diag.counters.find(key);
  return it == diag.counters.end() ? 0 : it->second;
}

std::uint64_t ceil_log2_plus_one(std::uint64_t points) {
  // ceil(log2(points + 1)) == bit_width(points) for positive integral points.
  REQUIRE(points > 0);
  return std::bit_width(points);
}

template <class W>
std::vector<ReferenceEvent> check_events_and_reference(
    const to::ScalesCase<W>& r, std::size_t* separate_events, std::uint64_t* candidate_sum,
    std::uint64_t* candidate_bound_sum, std::uint64_t* comparison_bound_sum, bool require_long_tail,
    bool require_saturated_tail) {
  const auto& st = r.os.states;
  const auto& joins = r.os.joins.joins;
  const auto& cal = r.c.jr.calendars;
  std::vector<ReferenceEvent> refs;
  std::uint64_t candidate_sum_local = 0;
  std::uint64_t candidate_bound = 0;
  std::uint64_t comparison_bound = 0;
  bool long_tail = false;
  bool saturated_tail = false;

  for (std::uint32_t j = 0; j < joins.size(); ++j) {
    const auto& ev = r.sc.events[j];
    if (ev.grid != OuterEventGrid::kSeparate) continue;
    ++*separate_events;
    INFO("separate join " << j);

    const std::uint32_t block_id = st.block[joins[j].a];
    const auto& block = r.sc.blocks[block_id];
    REQUIRE(block.kind != sssp::paper::outer::OuterBlockKind::kAligned);
    REQUIRE(block.s_vertex != sssp::kNoVertex);
    const Vertex x = r.c.aux.aux_vertex[block.s_vertex];
    REQUIRE(x < cal.graph_piece.size());
    const auto piece = cal.graph_piece[x];
    REQUIRE(piece < cal.graph_pieces.size());
    REQUIRE(piece < r.sc.piece_table.size());
    const auto& table = r.sc.piece_table[piece];
    REQUIRE(!table.empty());

    const std::size_t ir = cal.radius_index[x];
    const std::size_t iR = cal.upper_index[x];
    REQUIRE(ir >= kCalendarScaleOffset);
    REQUIRE(iR > ir);
    const std::size_t jr = ir - kCalendarScaleOffset;
    const std::size_t jR = iR - kCalendarScaleOffset;
    REQUIRE(jr == block.table_index);
    REQUIRE(jR < table.size());
    REQUIRE(table[jR] > r.c.aux.owner_distance[x]);

    const std::size_t jhi = jR + kK16SentinelDoublings;
    const bool saturated = jhi >= table.size();
    INFO("s_vertex " << block.s_vertex << " aux_x " << x << " ir " << ir << " iR " << iR << " Rv "
                     << r.c.aux.owner_distance[x] << " table_size " << table.size()
                     << " table_back " << table.back() << " jhi " << jhi);
    if (saturated) {
      REQUIRE(table.back() == WeightTraits<W>::infinity());
    }
    const std::size_t high = saturated ? table.size() - 1 : jhi;
    REQUIRE(high >= jr);
    const std::uint64_t width = static_cast<std::uint64_t>(high - jr + 1);
    const std::uint64_t bound = static_cast<std::uint64_t>(iR - ir) + 11;
    REQUIRE(width <= bound);
    candidate_bound += bound;
    candidate_sum_local += width;
    comparison_bound += ceil_log2_plus_one(width);
    long_tail = long_tail || table.size() > bound + 8;
    saturated_tail = saturated_tail || saturated;

    // Independent old implementation: full range from t_U to table.end().
    const auto first = table.begin() + static_cast<std::ptrdiff_t>(jr);
    const auto it = std::upper_bound(first, table.end(), joins[j].weight);
    REQUIRE(it != table.end());
    const std::size_t pos = static_cast<std::size_t>(it - table.begin()) - 1;
    REQUIRE(pos + 1 < table.size());
    REQUIRE(ev.index == pos - jr);
    REQUIRE(ev.lower == table[pos]);
    REQUIRE(ev.upper == table[pos + 1]);
    refs.push_back({ev.index, width});
  }

  if (require_long_tail) REQUIRE(long_tail);
  if (require_saturated_tail) REQUIRE(saturated_tail);
  *candidate_sum = candidate_sum_local;
  *candidate_bound_sum = candidate_bound;
  *comparison_bound_sum = comparison_bound;
  return refs;
}

template <class W>
void require_bounded_search_contract(const to::ScalesCase<W>& r, bool require_long_tail = false,
                                     bool require_saturated_tail = false) {
  std::size_t separate_events = 0;
  std::uint64_t candidate_sum = 0;
  std::uint64_t candidate_bound = 0;
  std::uint64_t comparison_bound = 0;
  const auto refs =
      check_events_and_reference(r, &separate_events, &candidate_sum, &candidate_bound,
                                 &comparison_bound, require_long_tail, require_saturated_tail);
  REQUIRE(separate_events > 0);
  REQUIRE(refs.size() == separate_events);

  // These are intentionally observable counters.  On the pre-repair code both
  // keys are absent and become zero here: that is the intended RED, not a
  // successful zero-work result.
  const std::uint64_t got_candidates = counter_or_zero(r.diag, kSearchCandidates);
  const std::uint64_t got_comparisons = counter_or_zero(r.diag, kSearchComparisons);
  INFO("separate events " << separate_events);
  INFO("candidate sum " << candidate_sum);
  INFO("candidate bound " << candidate_bound);
  INFO("comparison bound " << comparison_bound);
#if SSSP_DIAGNOSTICS
  CHECK(got_candidates > 0);
  CHECK(got_comparisons > 0);
  CHECK(got_candidates == candidate_sum);
  CHECK(got_candidates <= candidate_bound);
  CHECK(got_comparisons <= comparison_bound);
#else
  // ADR 0006: timed Release builds compile these counters out. Event semantics
  // and the independently derived window/sentinel assertions above still run.
  CHECK(got_candidates == 0);
  CHECK(got_comparisons == 0);
#endif
}

std::vector<Edge<double>> long_piece_tail_edges() {
  std::vector<Edge<double>> edges;
  // Adjacent radii differ by at most 16, so the generated Calendars remain a
  // single valid graph piece while its dyadic table has a long tail.
  for (Vertex v = 0; v < 26; ++v) {
    edges.push_back({v, v + 1, std::ldexp(1.0, static_cast<int>(4 * v))});
  }
  return edges;
}

std::vector<Edge<std::uint64_t>> saturated_piece_tail_edges() {
  std::vector<Edge<std::uint64_t>> edges;
  // Make the first two owner-spoke edges large.  The first touches the root,
  // while the second joins two nonpivot states and is therefore a significant
  // block-MST candidate at t_U.  Every nonroot auxiliary vertex has radius
  // 2^55, so the block's minimum-radius representative is itself at the
  // high-R endpoint.  The total root distance is 2^56 + 13, hence 2^7 R and
  // U+ are finite, while the 2^9 max-R grid target reaches the uint64 sentinel.
  edges.push_back({0, 1, std::uint64_t{1} << 55});
  edges.push_back({1, 2, std::uint64_t{1} << 55});
  for (Vertex v = 2; v < 15; ++v) edges.push_back({v, v + 1, std::uint64_t{1}});
  return edges;
}

}  // namespace

TEMPLATE_TEST_CASE("p8 separate bounded search matches full range", "[paper][outer][p8 separate]",
                   std::uint64_t, double) {
  using W = TestType;
  auto r =
      to::run_scales(to::make_outer_case<W>(6, to::level4_edges<W>(), 3, to::Names::kExactP1, 9));
  require_bounded_search_contract(r);
}

TEST_CASE("p8 separate long piece tail uses a local window", "[paper][outer][p8 separate]") {
  // Validity is established by make_outer_case/build_calendars/owner_distances;
  // this test does not manufacture a Calendars object by hand.
  auto r = to::run_scales(
      to::make_outer_case<double>(27, long_piece_tail_edges(), 64, to::Names::kExactP1, 1));
  require_bounded_search_contract(r, true, false);
}

TEST_CASE("p8 separate saturated sentinel remains a valid bounded endpoint",
          "[paper][outer][p8 separate]") {
  // The first owner distance is 2^55 and the final one is only slightly
  // larger.  Calendar scaling reaches the finite upper marker, while the
  // 2^9 max-R grid target saturates to infinity.
  auto r = to::run_scales(to::make_outer_case<std::uint64_t>(16, saturated_piece_tail_edges(), 64,
                                                             to::Names::kExactP1, 1));
  require_bounded_search_contract(r, false, true);
}
