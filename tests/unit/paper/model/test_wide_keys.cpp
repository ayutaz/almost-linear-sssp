// Numeric prerequisite for Alg 7: scaled uint64 lengths need more than 64 key bits.
#include <catch2/catch_test_macros.hpp>
#include <span>
#include <stdexcept>
#include <vector>

#include "paper/local/saturating.hpp"
#include "paper/model/length.hpp"
#include "paper/model/wide_length.hpp"
#include "paper/primitives/split_findmin.hpp"
#include "sssp/graph.hpp"

namespace {

template <class W>
void check_wide_key_contract() {
  // Keep the pre-fix test buildable: lack of support is a real assertion failure,
  // not an unrelated configure/build error in the remote evidence recorder.
  constexpr bool supported = sssp::paper::model::LengthScalar<W> &&
                             sssp::paper::SplitFindminKey<W> &&
                             requires { sssp::WeightTraits<W>::infinity(); };
  REQUIRE(supported);
  if constexpr (supported) {
    const W big = W{1} << 71;
    const W infinity = ~W{0};
    CHECK((sssp::WeightTraits<W>::infinity() == infinity));
    CHECK((sssp::WeightTraits<W>::checked_add(big, W{1}) == big + W{1}));
    CHECK((sssp::WeightTraits<W>::checked_add(infinity - W{2}, W{1}) == infinity - W{1}));
    CHECK_THROWS_AS(sssp::WeightTraits<W>::checked_add(infinity - W{1}, W{1}), std::overflow_error);
    CHECK((sssp::paper::sat::add(infinity - W{1}, W{2}) == infinity));
    CHECK((sssp::paper::sat::mul_pow2(W{1} << 62, 7) == W{1} << 69));
    const auto graph = sssp::CsrGraph<W>::from_edges(2, {{0, 1, big}});
    CHECK((graph.arcs(0)[0].weight == big));

    const sssp::paper::model::LenOps<W> ops;
    using Length = sssp::paper::model::Len<W>;
    CHECK((ops.add(Length::finite(big), Length::finite(W{1})).value() == big + W{1}));
    CHECK_THROWS_AS(Length::finite(infinity), std::invalid_argument);
    CHECK_THROWS_AS(ops.add(Length::finite(infinity - W{1}), Length::finite(W{1})),
                    std::overflow_error);

    std::vector<W> keys{big + W{4}, big + W{2}, infinity, big + W{3}};
    sssp::paper::SplitFindmin<W> sfm{std::span<const W>(keys)};
    CHECK(sfm.query(0).index == 1);
    CHECK((sfm.query(0).key == big + W{2}));
    REQUIRE(sfm.split(2));
    CHECK(sfm.query(3).index == 3);
    sfm.decrease(2, big + W{1});
    CHECK(sfm.query(3).index == 2);
    CHECK((sfm.query(3).key == big + W{1}));
    CHECK(sfm.query(0).index == 1);
  }
}

}  // namespace

TEST_CASE("wide keys preserve scaled uint64 values and exact sentinel semantics",
          "[paper][model][length][split_findmin][wide_keys]") {
  check_wide_key_contract<sssp::paper::detail::UInt128>();
}
