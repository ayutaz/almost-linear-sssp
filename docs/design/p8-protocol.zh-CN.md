# P8 主实验多种子预注册协议

[English](p8-protocol.md) | [日本語](p8-protocol.ja.md) | **简体中文**

本文档在 pilot 及其严格的仅分析 replay 之后冻结 P8 主实验范围。它规定计划、记录规则和主张边界，
不包含主实验性能结果。实际测量和拟合均在 GitHub Actions 上进行；本地执行不能替代 CI。

## 1. 范围与主张边界

主实验在 `uniform_int`、`uint64` 权重的 ER 图上比较七个确定性实现，以及下述 paper-experimental
Mode B 设置。这是给定 hosted VM 条件下的经验比较，不证明论文的期望时间定理，也不形成全局性能主张。
`practical-local` 是 paper-inspired 实现，不是论文算法本身。

六条曲线是密度 `d ∈ {2,16}` 与 graph seed `G ∈ {1,17,1000}` 的笛卡尔积。一条曲线的全部规模、
算法/设置、solver seed、试验和两个 build 均放在同一台 VM 上。不同曲线可能使用不同 VM，不能把它们
当成同一台机器进行 pooling。

## 2. 冻结的主实验配置

| 字段 | 冻结值 |
|---|---|
| 图类型 | `er` |
| 密度 | `2`、`16` |
| graph seed | `1`、`17`、`1000` |
| 规模 `n` | `100`、`1000`、`10000`、`100000` |
| 权重分布/类型 | `uniform_int` / `uint64` |
| source 数 | `1` |
| order seed | `20261202` |
| 确定性算法 | `dijkstra-binary`、`dijkstra-4ary`、`dijkstra-fibonacci`、`dijkstra-radix`、`paper-faithful`、`paper-faithful-d1`、`practical-local` |
| Mode B 算法/设置 | 仅 `paper-experimental` / `q03-both-forced-b64-l4` |
| Mode B solver seed | `1`、`17`、`1000` |
| Release 重复 | 3 次 trial + 1 次 warm-up |
| Release-diag 重复 | 1 次 trial + 0 次 warm-up |
| process timeout | 整个进程 deadline 180 秒 |
| Linux memory cap | 6000 MiB，`RLIMIT_AS` |
| 曲线并行度 | 同时最多4条曲线 |
| 显式 scan 排除 | 无 |

确定性算法按每个规模、每个 build 计划一个 job。Mode B 按每个规模、build 和 solver seed 计划一个 job。
因此每条曲线有40个 Release job和40个 Release-diag job，共80个 job；六条曲线共480个 planned job。
确定性算法使用 canonical null solver-seed identity。Mode B 的 `setting` 和 `solver_seed` 属于 identity，必须完全匹配。

若所有 planned process 都成功，记录计划为 Release 960行（timed trial 720行、warm-up 240行），以及
diagnostic 240行。这些是计划数，不是观测结果。warm-up、失败、partial prefix和diagnostic timing不能
混入 Release timing sample。

## 3. 预算与 CI 执行

当前 runner 的预算公式为每条曲线 `80 * (180 + 10) + 900 = 16100`秒（268.33分钟），低于每曲线350分钟
上限。六条曲线以 max-parallel 4运行，至少需要两个波次。不保证壁钟完成时间。

checked `release` binary 关闭 diagnostics，提供 primary timing。checked `release-diag` 开启 diagnostics，
提供 operation counter、fallback 和 retry 信息。两个 build 使用同一图、source、order seed和planned identity。
实际运行、拟合与报告生成均在 GitHub Actions 上完成。本协议不要求新增 plot artifact。

## 4. provenance 与 fail-closed 验证

测量 source 与 checked binary 的 source SHA 为 `364834b58876ebe9033d77dbc357ad01438fcaa5`。
checked binary archive 的 SHA-256 为
`fcc324509b36650aede8c7a1ff83f5c9ab660909bbf4a5be6a83a93e26dda830`；checked binary manifest 的 SHA-256 为
`ec7ac718a69c8635d50a0bda602b645935cc2e8642538ae2e8cce0b0b27681ab`。

注册时单独记录 protocol commit SHA，与 workflow/source commit 分开；该值由注册时的 CI 提供，不能自引用。
测量前 Actions 验证 provider artifact digest、原始 job artifacts、checked source/binaries、clean environment、
保存的 canonical plan，以及 source/run/curve/VM nonce identity。任何不一致都 fail closed。原始 pilot archive
保持不变并复用；不在本地 rebuild，也不默默替换。

## 5. 记录、失败与 audit

每个 planned attempt 保存 start/finish receipt、log、stderr和raw records。exit 0 的 partial prefix保留在 raw
中，但不算成功。`memory_limit`、timeout、interrupt、receipt缺失、source/build identity不合法或 trial identity
不完整的 process，均保留为明确失败或 censored process。audit 可以说明全部 attempt 已有记录，同时
`all_complete=false`；二者是不同属性。

report必须保留 expected job/size/graph-seed/solver-seed identity和失败计数。只要缺少或重复任何必要的 size、
graph seed、solver seed、source、build或 trial/warm-up identity，就拒绝 timing fit。失败不能替换为0、插值或
假定的elapsed time。

fallback按原因报告，并列出原始 `(n,m)` 与缩约后 `(N,m')` 分母。记录的正 volume不截断，分母为0或缺失则为
`undefined`。真实 operation counter和retry record保留原始 solver-seed identity。除非存在独立 schema field，
construction time均为 `not measured`。

## 6. 分析与不确定性

primary scaling fit只使用成功的 Release trial rows，并要求四个规模以及全部 planned graph/solver/trial/source
identity。统计输出 median、mean、p95、标准差（总体 `ddof=0`）、`n`、min和max。p95采用顺序统计量线性插值，
小样本时仅作参考。warm-up、失败、partial和diagnostic rows不进入 timing statistics。

聚合使用 nested 规则：先在每个 solver seed 内取 trial median，再在每个 graph seed 内取 solver-seed median，
最后拟合 graph-seed curve。solver seed是nested的，不能合并 graph 和 solver 轴。graph-seed bootstrap以三个
graph seed作为独立 cluster，但每条曲线在 hosted VM 上测量，因此它是 exploratory，VM 效应与 graph cluster
相混杂。cluster不足时，fit或bootstrap必须明确拒绝。

`release-diag` timing不是 Release performance sample。若展示，只能作为观测参考；diagnostic另行汇总为 full
operation counter、fallback-by-reason和retry records。diagnostic timing不用于 primary fit。

## 7. Pilot 证据与边界

原始 pilot 是 workflow run `46914954660`。48个 planned/attempted/finished job中，44个 complete、4个 failed。
4个失败全部是 Mode B、`n=1000000`、graph seed 1、solver seed 1/17，并同时发生在 Release 和 Release-diag；
它们是 allocation failure且 timing 为 null。原始 report 因缺少 `inventory.curve` 而失败。

严格的仅分析 replay `46926710245` 使用 analysis source
`f48c7f95b49d9cdf54d0df66cf0d775969ae7b12` 成功，保留114条 raw、114条 usable和4条 failure record。原始
inventory与replay inventory的 SHA-256 相同：
`AEBB35733907711D72C5C85F1B34B537A2AC5747B78CCBFF4D462B4EA376C1E7`。replay不是新的测量。由于只有一个
graph seed，所有 graph-cluster bootstrap均正确拒绝；Mode B Release fit因 `n=1000000` 不完整而拒绝；
diagnostic timing fit按设计拒绝。

其他三个 Mode B 设置（`q03-outer-forced-b64`、`q03-both-forced-b1024-l31`、`q03-scaled-L3-L2`）保留在
codebase中，但不属于本研究范围；不能默默改标为失败或删除。`n=1000000` 的 pilot failures保留在 pilot
archive中，属于预注册主实验范围之外。本协议不声称完整复现论文。

## 8. 注册与完成门槛

测量之前，要求已接受的pilot/replay、精确二进制source的CI/sanitizer、已注册plan、提供方字节reuse验证，
以及每曲线budget check。新执行控制的full gate可以与测量并行，但合并必须等待该精确检查点的CI和sanitizer成功。
六条主曲线在执行后audit。所有实际fit均在Actions上完成，并保留raw artifacts、receipts、inventories、
failure/refusal summaries和provenance。
