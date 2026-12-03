# almost-linear-sssp

[English](README.md) | [日本語](README.ja.md) | **简体中文**

## 研究预发布版（2026-12-03）

[v0.1.0-rc.1](https://github.com/ayutaz/almost-linear-sssp/releases/tag/v0.1.0-rc.1)已公开，包含经验证的Linux x86_64与macOS arm64工具。[发布验证记录](docs/releases/v0.1.0-rc.1-validation.json)保留确切源码、CI/sanitizer结果、分发文件哈希及匿名公开下载验证。论文完整复现仍有未解决问题，详见发布说明与P8报告。

## P8后续调查（2026-12-03）

P8修复及有限范围的模型与输入契约验证见[限定结果报告](docs/reports/p8-results.zh-CN.md)。预注册主实验及最终CI/sanitizer均已在GitHub Actions上成功：主实验480个进程全部完成，失败与缺失均为0。已接受的pilot及百万顶点失败4例单独保留。一般实数正确性、终止性及完整期望工作量账本仍未解决，尚未确立论文完整复现。 既有95.15%行覆盖率属于原快照，P8没有重新测量覆盖率。

本项目独立复现、验证并评测论文
**"Linear Single-Source Shortest Path, Almost"**(作者 Iman Gholami、MohammadTaghi Hajiaghayi,
[arXiv:2611.34911v1](https://arxiv.org/abs/2611.34911))。

我们用 C++20 实现论文中的算法,用独立的参照实现(oracle)检验结果,
并将接受的运行与 Dijkstra 基线比较。本项目与论文作者
没有任何关系。

> **状态:正确性修复、有限范围评审及标准测量分析均已完成。**
> 第 2–8 节及外层构造已实现。修复后的源码通过 Linux CI 和 sanitizer;
> `src/paper` 的唯一可执行行覆盖率为 10268/10791(95.15%)。
> 标准32个条件均已测量并分析，保留失败进程与拒绝拟合，探索性结果现已提供。
> 修复后的外层构造与模式 B 的独立智能体评审记录有限范围PASS,完整CI/sanitizer均成功。

## 目录

- [当前状态](#当前状态)
- [一段话介绍论文](#一段话介绍论文)
- [为什么阈值很重要](#为什么阈值很重要)
- [快速开始](#快速开始)
- [算法](#算法)
- [如何检验正确性](#如何检验正确性)
- [基准测试](#基准测试)
- [仓库结构](#仓库结构)
- [文档](#文档)
- [相关工作](#相关工作)
- [引用](#引用)
- [许可证](#许可证)
- [免责声明](#免责声明)

## 当前状态

2026-12-02 的本地整合状态。下列 SHA 标识验证对象,
并不表示远程 `main` 已包含全部本地变更。

| 模块 | 状态 |
|---|---|
| 图库:CSR、邻接表、边列表;edge-list 与 DIMACS `.gr` 格式的读写 | 已完成 |
| 可复现的图生成器与命令行工具 `sssp_gen` | 已完成 |
| 基线:Bellman–Ford;基于二叉堆、4 叉堆、Fibonacci 堆和 radix 堆的 Dijkstra | 已完成 |
| 验证:最短路径树检查器、精确有理数参照实现、操作计数器 `Counted<W>` | 已完成 |
| 差分测试框架、基准测试运行器(`sssp_bench_runner`、`sssp_bench`)和规模拟合(scaling-fit)工具 | 已完成 |
| 模式 A(paper-faithful),第 2–8 节,包括外层构造(Algorithm 8 l.8–17) | 已实现 |
| 模式 A 各组件的验证 | 计划中的 origin/calendar、double-gap 与 wide-key 修复已整合;验证范围与剩余限制见 [correctness-review](docs/reports/correctness-review.zh-CN.md) |
| 模式 A 各组件的独立正确性评审 | [docs/reviews/](docs/reviews/)中有四份历史报告;修复后已核对发现。[修复后的独立智能体评审](docs/reviews/P4-REVIEW-outer-mode-b-20261202.md)在`eb0ae58`上对外层/模式 B及D-35/D-36记录有限范围PASS,完整CI/sanitizer均成功 |
| 模式 B(paper-experimental):可配置的阈值 | 四个具名 Q-03 设置已注册;差分矩阵覆盖全部十个生成器系列、至少 20 个 solver seed;SC-14 检查包含 300 个实际存在未对齐块的输入 |
| 模式 C(practical-optimized) | 第一个版本:`practical-local`(见[算法](#算法)) |
| CI(GitHub Actions 的 `ci` 和 `sanitizer`,分片运行) | 测量源码`2cf8ceb`、覆盖率修复`68277c2`与评审源码`eb0ae58`均通过两项门禁;算法/build输入一致 |
| 论文部分的可执行行覆盖率 | 10268/10791(95.15%),保留全部 523 个未命中行;[汇总与来源](results/summary/paper_line_coverage_provenance.json) |
| 基准测试结果 | 标准测量[46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109)：3456个进程已尝试并结束，3130完整、326失败；仅分析[46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251)成功；[结果与拒绝拟合](docs/reports/scaling.zh-CN.md) |

详细的任务列表见 [docs/TASKS.md](docs/TASKS.md),当前进展摘要见
[docs/PROGRESS.md](docs/PROGRESS.md)。论文各条目的状态见
[docs/PAPER_MAPPING.md](docs/PAPER_MAPPING.md)。

## 一段话介绍论文

给定一个有 `n` 个顶点、`m` 条边、边长为非负实数的无向图,
单源最短路径(SSSP)问题要求出从一个源点到其余所有顶点的距离。
使用 Fibonacci 堆的 Dijkstra 算法耗时 `O(m + n log n)`。论文声称,在
*比较–加法模型*(comparison–addition model)下,算法的期望运行时间为 **`O(m + n log log log n)`**;
该模型只允许对边长做比较和加法(不能取整,也不能利用位运算技巧)。
只要 `m` 不小于 `n log log log n`,这就是线性时间。该算法是随机化的,但属于 *Las Vegas* 型:
每一次终止的运行都会返回精确的距离,随机性只影响运行时间。
算法的组成部分包括:基于最小生成树把图划分成若干区域、每个区域设一个"枢纽点"(pivot);
通过随机采样为枢纽点之间的短路径给出证明;为每个顶点计算辅助坐标;以及一个沿着
强连通分量的有序层次结构求出距离的过程。

## 为什么阈值很重要

这是到目前为止最重要的发现,它决定了整个项目的结构。

论文只在输入足够大时才使用完整的构造。对于有 `N` 个顶点的输入,
记 `L_N = ⌈log2(N + 2)⌉`(第 2 节),论文要求:

- **外层构造:** `N > L_N^64`;更小的输入进入运行 Dijkstra 的基础情形(base case);
- **局部构造**(作用于小的子块):`N > 2 · L_N^4`;更小的子块进入一个简单的
  Kruskal 式基础情形。

我们用任意精度整数算出了精确的边界
([docs/research/thresholds.zh-CN.md](docs/research/thresholds.zh-CN.md)):

| 条件 | 首次成立的 `N` |
|---|---|
| 外层,`N > L_N^64` | `589^64 + 1` ≈ 1.9 × 10^177(在其上方不远处的一个短区间内又不成立;对所有 `N ≥ 590^64 + 1` ≈ 2.2 × 10^177 都成立) |
| 局部,`N > 2 · L_N^4` | 209,953(`2 · 18^4 = 209,952`) |

| `N` | `L_N` | 外层构造是否运行? | 局部条件是否成立? |
|---|---|---|---|
| 10^3 | 10 | 否(`L_N^64` ≈ 2^213) | 否(需要 `N > 20,000`) |
| 10^5 | 17 | 否(≈ 2^262) | 否(需要 `N > 167,042`) |
| 10^6 | 20 | 否(≈ 2^277) | 是(`N > 320,000`) |
| 10^8 | 27 | 否(≈ 2^304) | 是(`N > 1,062,882`) |
| 任意 `N < 2^64` | ≤ 65 | **否**,因为 `L_N^64 ≥ 2^64 > N` | — |

因此,严格按论文实现的代码**在任何能放进内存的输入上都只会运行基础情形(Dijkstra)**,
并把这一点记录在诊断信息中。局部构造只会在外层构造内部被调用,
所以它同样不会运行。外层构造已经实现,但在论文的阈值下,
只有直接调用它才会进入。对 paper-faithful 入口计时,测到的是
Dijkstra 加上一些预处理,而不是论文提出的新方法。

为了如实地研究论文的构造,本项目把三种模式严格分开
([ADR 0003](docs/adr/0003-three-implementation-modes.zh-CN.md)):

| 模式 | 目录 | 内容 | 用途 |
|---|---|---|---|
| **A** paper-faithful | `src/paper/` | 阈值与论文完全一致,用不会溢出的整数运算判定。每次进入基础情形都会被记录。 | 按原样复现论文。在实际输入上运行的就是基础情形;变体 `paper-faithful-d1` 把基础情形中基于扫描的 Dijkstra 换成二叉堆版本(偏差 D-1,[ADR 0008](docs/adr/0008-mode-a-outer-base-case-variants.zh-CN.md))。 |
| **B** paper-experimental | `src/experimental/paper_experimental/` | 保留论文的结构并使用相同的共享组件,但采用更小、可配置的规模阈值。正确性证明所依赖的常数保持不变,或根据新的规模重新推导([thresholds.md §6](docs/research/thresholds.zh-CN.md))。 | 在能放进内存的规模上运行论文的构造(第 5–8 节),并验证每一个结果。无法确认正确性的输入一律算作失败。 |
| **C** practical-optimized | `src/experimental/practical/` | 任何优化都可以,前提是结果正确并且明确标注。这不是论文的算法。 | 追求实际速度。 |

只有模式 A 才会被称为"论文的算法"。今后报告的每一个计时结果旁边,
都会注明由基础情形处理的顶点和边所占的比例。

## 快速开始

环境要求:macOS 或 Linux,支持 C++20 的编译器(开发和测试使用 Apple Clang 与 LLVM Clang),
CMake ≥ 3.24,Ninja,以及用于管理 Python ≥ 3.12 的 [uv](https://docs.astral.sh/uv/)。
CI 和贡献者还需要 clang-format 与 clang-tidy。

```bash
make bootstrap                 # 检查工具链,安装缺失的工具,运行 `uv sync` 并配置 debug 预设
                               # (./scripts/bootstrap.sh --check 只报告,不安装任何东西)
make build                     # 配置并构建 debug preset,输出到 build/debug/
make test                      # 运行 C++ 测试(ctest)和 Python 测试(pytest)

./build/debug/sssp_gen --list  # 列出图生成器和权重分布
./build/debug/sssp_gen --type er --n 1000 --avg-degree 4 --weights uniform_int --seed 1 --out g.txt
./build/debug/sssp_run --graph g.txt --algorithm dijkstra_binary --source 0 --verify

make fetch-paper               # 把论文下载到 .cache/paper/(永不提交到仓库)
```

同一个种子在任何平台上都会生成同一张图。`sssp_run` 在一张图上运行一个算法,
加上 `--verify` 时会用最短路径树验证器检查结果。其他构建
preset(`release`、`sanitizer`、`coverage`、`ci` 等)见
[CMakePresets.json](CMakePresets.json),例如 `make build PRESET=release`。参与贡献之前,
请先运行 `make verify`(见 [CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md))。

## 算法

| 算法 | 函数 / 位置 | 权重类型 | 状态 |
|---|---|---|---|
| Bellman–Ford(按轮松弛;用作 oracle) | `sssp::baseline::bellman_ford` | `uint64_t`、`double` | 已完成 |
| Dijkstra,二叉堆(惰性删除) | `sssp::baseline::dijkstra_binary_heap` | `uint64_t`、`double` | 已完成 |
| Dijkstra,4 叉堆(decrease-key) | `sssp::baseline::dijkstra_4ary_heap` | `uint64_t`、`double` | 已完成 |
| Dijkstra,Fibonacci 堆 | `sssp::baseline::dijkstra_fibonacci_heap` | `uint64_t`、`double` | 已完成 |
| Dijkstra,radix 堆 | `sssp::baseline::dijkstra_radix_heap` | 仅 `uint64_t` | 已完成 |
| 论文第 1–3 节:模型、字运算、基础原语(MST、有序 union–find、LCA / level ancestor、split–findmin) | `src/paper/model/`、`src/paper/primitives/`(模式 A) | `uint64_t`、`double` | 已实现;部分 VERIFIED |
| 论文第 4 节:有序层次结构的求值 | `src/paper/hierarchy/`(模式 A) | `uint64_t`、`double` | 已实现;origin 与向外舍入 gap 修复已整合(D-35),在不改变容差的条件下验证 |
| 论文第 5 节:局部层次结构 | `src/paper/local/`(模式 A) | `uint64_t`、`double` | 已实现;大部分 VERIFIED |
| 论文第 6 节:枢纽点路径证书 | `src/paper/pivots/`(模式 A) | `uint64_t`、`double` | 已实现;部分 VERIFIED |
| 论文第 7 节:到 owner 枢纽点的辅助距离 | `src/paper/owner/`(模式 A) | `uint64_t`、`double` | 已实现;VERIFIED |
| 论文第 8 节:外层层次结构与主算法(`paper-faithful`、`paper-faithful-d1`) | `src/paper/outer/`、`sssp::paper::paper_sssp`(模式 A) | `uint64_t`、`double` | 已实现;基础情形路径 VERIFIED;uint64 宽辅助键已整合(D-36),上游与 double 限制仍保留 |
| 论文(阈值可配置) | `sssp::paper_experimental::paper_sssp`(模式 B) | `uint64_t`、`double` | 四个具名设置已注册并通过差分测试;一般实数权重的接受范围有限 |
| `practical-local`:受论文启发的 SSSP,基于局部层次结构和层次结构求值构建;不含外层构造,也不声称具有论文的运行时间 | `sssp::practical::local_sssp`(模式 C) | `uint64_t`(基准测试运行器只接受 `uint64_t`) | 已完成 |
| 其他实用优化 | 模式 C | — | 计划中 |

状态用语与 [docs/PAPER_MAPPING.md](docs/PAPER_MAPPING.md) 一致:**VERIFIED** 表示已与独立的
oracle 比对(对于完整的 SSSP,还要通过最短路径树验证器),并通过了性质测试;**GREEN** 表示
单元测试通过,但尚未满足上述条件,或者某个已知缺陷使该行停留在 GREEN。与论文的每一处偏差
都以 `D-<n>` 的形式列在该文件中。

所有基线共用同一个扫描循环,使用本仓库自己实现的堆,并统计相同的操作
([docs/design/baselines.zh-CN.md](docs/design/baselines.zh-CN.md))。

## 如何检验正确性

正确性优先于速度。每个实现都由与其不共享代码的
工具来检验:

- **独立的 oracle。** Bellman–Ford;它本身又在*所有*小规模带权简单图上、从每个源点出发,
  与 Floyd–Warshall 做了比对(穷举枚举)。
- **最短路径树验证器**(`sssp::verify_sssp`)。它检查 `dist[source] = 0`、没有任何边还能缩短距离、
  每条树边都是紧的(tight)、沿父指针能回到源点,
  以及恰好是不可达的顶点距离为无穷大。这样无需信任算法本身
  就能证明结果正确。
- **精确有理数参照实现。** 针对浮点输入的 Python oracle,使用精确分数计算
  (`tests/python/reference/`)。
- **精确比较与带容差比较。** 整数权重必须完全一致。`double` 结果按
  [docs/design/numerics.zh-CN.md](docs/design/numerics.zh-CN.md) 中推导的舍入误差界进行比较;
  绝不为了让测试通过而放宽容差,
  并且所有构建都禁用 fast-math。
- **操作计数。** `Counted<W>` 包装权重类型,统计比较和加法的次数,
  以便检验是否遵守比较–加法模型。
- **回归测试。** 发现的每一个反例都会被最小化,并保存在 `tests/regression/` 中。
- **独立评审。** 没有参与编写代码的评审者尝试攻破每一组组件,
  并把结论记录在 [docs/reviews/](docs/reviews/) 中。
- **不允许静默回退。** 只要某个实现用直接搜索代替论文的构造来处理输入的一部分,
  就会把这件事记录到 `Diagnostics.fallbacks` 中。

代码采用测试先行的方式编写,每个任务失败与通过的测试运行记录
都保存在 `docs/tdd/tasks/` 中。

## 基准测试

标准研究在GitHub Actions上使用通过完整检查的精确源码`2cf8ceb`完成全部32个系列/权重/度数组合,
名义规模100–1000000。3456个计划进程均已尝试并结束:3130完整,326失败
（6000MiB虚拟地址上限下262次分配失败、64次进程timeout）。不完整、中断和缺失均为0;
64个百万顶点scan任务为单独的明确排除。每个组合的全部算法、设置、规模和两种已检查构建
均在同一VM运行。全体重审及分析源码`de5ef23`的仅分析run 46792837251均已成功，测量源码另行记录。工件hash与进程清单保留在
[cohort manifest](results/summary/standard/cohort.json)。

[规模分析报告](docs/reports/scaling.zh-CN.md)列出实际拟合、真实操作计数与拟合拒绝；[分析包](results/summary/standard/analysis/README.zh-CN.md)按原始字节保存全部七份CSV。原report runner通信中断的原因仍未知；成功重分析重新审计相同32个工件，没有重测。分析源码的完整CI 46792835194与sanitizer 46792839352也已成功。事先选定的ER/constant/d4比较包含全部11种设置；仅有三个完整计时规模的两个Mode B系列继续拒绝拟合。

测量规程已事先确定([docs/design/benchmark_protocol.zh-CN.md](docs/design/benchmark_protocol.zh-CN.md)):
使用 Release 构建并在编译时去掉诊断代码;所有算法使用相同的 CSR 图、相同的输入、相同的机器、
相同的预热和重复次数;图的构建不计入时间;每个结果都必须先通过验证才算数;运行环境的元数据
与结果一同保存;报告中位数、平均值、p95、标准差和样本数;加速比以二叉堆 Dijkstra 为基准;
论文算法的每个计时结果旁都注明基础情形
所占的比例。

计时使用诊断 OFF 的 Release 构建(每个源点预热一次、试验五次,共两个源点);
操作计数使用独立的诊断 ON 构建(每个源点三次)。graph seed 与 solver seed 均固定为 1。
十个计时样本的 p95 仅作描述。每个进程上限为 120 秒与 6000MiB 虚拟地址空间;
失败及不完整进程与接受的样本分别统计。fallback 占比按原因报告,并列出原始与收缩后分母。

托管 runner 的值属于共享 VM 上的探索性观测,不能确定专用机器性能、随机输入/seed 下的期望时间或论文的复杂度上界。
在这些规模下模式 A 总是进入已记录的基础情形。检查过的工件、失败边界与进展见
[当前复现评估](docs/reports/reproduction.zh-CN.md)。

各套件也可通过 `make benchmark-smoke`、`make benchmark` 和 `make benchmark-full` 运行,
用 `make report` 汇总,用 `make scaling` 拟合。本次继续工作使用 Actions 进行 Linux 构建、测试、测量与分析。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `include/sssp/` | 公共头文件:图类型(`CsrGraph`)、结果(`SsspResult`、`Diagnostics`)、基线、论文算法的入口、生成器、IO、验证、基准测试运行器 |
| `src/baseline/` | Bellman–Ford 和各种 Dijkstra 变体,以及它们使用的堆 |
| `src/graph/`、`src/verify/` | 图的读写与生成器;最短路径验证 |
| `src/paper/` | 模式 A,忠实于论文:`model/`、`primitives/`、`hierarchy/`、`local/`、`pivots/`、`owner/`、`outer/` |
| `src/experimental/` | 模式 B(`paper_experimental/`)和模式 C(`practical/`) |
| `src/bench_runner/` | `sssp_bench_runner` 背后的基准测试运行器库 |
| `tools/` | 命令行工具(`sssp_gen`、`sssp_run`、`sssp_bench_runner`) |
| `tests/` | C++ 测试(Catch2:unit、integration、differential、property、regression)和 Python 测试(pytest) |
| `benchmarks/`、`scripts/` | 基准测试驱动程序和脚本(环境准备、论文下载、基准测试运行、结果分析、规模拟合) |
| `docs/` | 研究笔记、论文与代码的对应表、设计文档、决策记录、评审、报告、任务跟踪 |

## 文档

请从 [docs/README.zh-CN.md](docs/README.zh-CN.md) 开始阅读,其中说明了 `docs/` 下每份文档的内容、
面向的读者以及阅读顺序。大多数文档都有英文、日文(`.ja.md`)和
简体中文(`.zh-CN.md`)三个版本,放在同一目录下。工作文件(任务列表、进展记录)
与原评审者报告只有英文版。当前正确性与复现报告均有三种语言版本。

## 相关工作

在本问题设定(无向图、非负实数权重、
比较–加法模型)下,此前的最好结果包括 Duan、Mao、Shu 和 Yin(FOCS 2023,
`O(m √(log n · log log n))`,随机化)、Yan 对其的去随机化(SOSA 2026),以及 Kadria 和 Roditty 2026 年的
预印本。经典的参照点包括使用 Fibonacci 堆的 Dijkstra、Thorup 针对整数权重的线性时间算法(1999),
以及 Pettie 和 Ramachandran(2005)。
同一篇论文至少还有一个其他的公开实现。
[docs/research/prior_work_and_oss.zh-CN.md](docs/research/prior_work_and_oss.zh-CN.md) 列出了这些工作和现有的开源代码,
并注明了许可证以及它们与本项目的可比程度。

## 引用

如果使用本软件,请引用原论文,并在适当时引用本软件。

```bibtex
@misc{gholami2026linear,
  title         = {Linear Single-Source Shortest Path, Almost},
  author        = {Gholami, Iman and Hajiaghayi, MohammadTaghi},
  year          = {2026},
  eprint        = {2611.34911},
  archivePrefix = {arXiv},
  note          = {Version 1}
}
```

本软件自身的引用元数据见 [CITATION.cff](CITATION.cff)。

## 许可证

本仓库中的代码和文档以 [MIT 许可证](LICENSE) 发布。

本仓库**不**包含论文。arXiv 发布该论文所用的许可证不允许再分发,
因此 `make fetch-paper` 会把论文下载到已被 git 忽略的 `.cache/paper/` 中
([ADR 0005](docs/adr/0005-paper-not-redistributed.zh-CN.md))。本仓库中的文档
通过节号、引理编号和算法编号来引用论文,而不是摘录原文。

## 免责声明

本项目是独立的复现工作,与论文作者没有关联,也未获得其认可。
实现中或我们对论文理解上的任何错误,都由我们负责。如果这里的结果与论文不一致,
首先应当怀疑的是我们的复现;我们会把这类问题和偏差
公开记录在 [docs/PAPER_MAPPING.md](docs/PAPER_MAPPING.md) 和
[docs/adr/](docs/adr/) 中。
