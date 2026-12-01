#pragma once
// The benchmark adapter accepts named, auditable Q-03 settings only.
#include <charconv>
#include <cstdint>
#include <string>
#include <system_error>

#include "experimental/paper_experimental/thresholds.hpp"
#include "sssp/bench_runner.hpp"

namespace sssp::bench::detail {
struct ModeBOptions {
  std::string setting;
  paper_experimental::PaperParams params;
  std::uint64_t rng_seed = 1;
};
inline ModeBOptions mode_b_options(const Json& values) {
  for (const auto& [key, value] : values.items()) {
    static_cast<void>(value);
    if (key != "setting" && key != "rng_seed") {
      throw RunnerError(kExitUsage, "paper-experimental: unknown parameter '" + key + "'");
    }
  }
  const auto* name = values.find("setting");
  if (name != nullptr && name->kind() != Json::Kind::kString) {
    throw RunnerError(kExitUsage, "paper-experimental: setting must be a Q-03 name");
  }
  const std::string setting = name == nullptr ? "q03-outer-forced-b64" : name->as_string();
  std::uint64_t seed = 1;
  if (const auto* value = values.find("rng_seed")) {
    if (!value->is_integer()) {
      throw RunnerError(kExitUsage, "paper-experimental: rng_seed must be a uint64 integer");
    }
    const auto& text = value->number_text();
    const auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), seed);
    if (error != std::errc{} || end != text.data() + text.size()) {
      throw RunnerError(kExitUsage, "paper-experimental: rng_seed must fit uint64");
    }
  }
  for (const auto& entry : paper_experimental::q03_threshold_settings()) {
    if (entry.name == setting) return {setting, entry.params, seed};
  }
  throw RunnerError(kExitUsage, "paper-experimental: unknown Q-03 setting '" + setting + "'");
}
}  // namespace sssp::bench::detail
