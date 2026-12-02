# 文档导读

[English](README.md) | [日本語](README.ja.md) | **简体中文**

## P8后续调查（2026-12-03）

P8修复及有限范围的模型与输入契约验证见[限定结果报告](reports/p8-results.zh-CN.md)。预注册主实验及最终CI/sanitizer均已在GitHub Actions上成功：主实验480个进程全部完成，失败与缺失均为0。已接受的pilot及百万顶点失败4例单独保留。一般实数正确性、终止性及完整期望工作量账本仍未解决，尚未确立论文完整复现。 既有95.15%行覆盖率属于原快照，P8没有重新测量覆盖率。

本页说明 `docs/` 下有哪些内容、各部分面向哪些读者,以及建议的阅读顺序。
项目概览请见[顶层 README](../README.zh-CN.md)。

大多数文档都有三种语言版本,放在同一目录下:英文(`<name>.md`)、日文
(`<name>.ja.md`)和简体中文(`<name>.zh-CN.md`)。[语言](#语言)一节
列出了哪些文档只有英文版。文件名、节号、命令和标识符
在所有语言版本中都相同。

## 从哪里开始

| 如果你想…… | 按以下顺序阅读 |
|---|---|
| 了解项目目前的发现 | [../README.zh-CN.md](../README.zh-CN.md) → [research/thresholds.zh-CN.md](research/thresholds.zh-CN.md) §2–§3 → [ADR 0003](adr/0003-three-implementation-modes.zh-CN.md) → [ADR 0008](adr/0008-mode-a-outer-base-case-variants.zh-CN.md) |
| 查看复现了哪些内容、检验得有多充分 | [PAPER_MAPPING.md](PAPER_MAPPING.md) → [reviews/](reviews/) → [reports/reproduction.zh-CN.md](reports/reproduction.zh-CN.md) |
| 查看哪些已完成、接下来做什么 | [PROGRESS.md](PROGRESS.md) → [TASKS.md](TASKS.md) |
| 实现论文的某个部分 | [research/README.zh-CN.md](research/README.zh-CN.md) → 你负责的那一节的笔记 → [PAPER_MAPPING.md](PAPER_MAPPING.md) → [research/open-questions.zh-CN.md](research/open-questions.zh-CN.md) → [tdd/README.md](tdd/README.md) |
| 开发图库、基线或验证工具 | [design/graph_library.zh-CN.md](design/graph_library.zh-CN.md)、[design/baselines.zh-CN.md](design/baselines.zh-CN.md)、[design/numerics.zh-CN.md](design/numerics.zh-CN.md) |
| 运行或评审基准测试 | [design/benchmark_protocol.zh-CN.md](design/benchmark_protocol.zh-CN.md) → [design/benchmark_schema.zh-CN.md](design/benchmark_schema.zh-CN.md) → [design/benchmark_runner_cli.zh-CN.md](design/benchmark_runner_cli.zh-CN.md) → [research/prior_work_and_oss.zh-CN.md](research/prior_work_and_oss.zh-CN.md) |
| 修改 CI 或工具 | [design/ci.zh-CN.md](design/ci.zh-CN.md)、[design/harness.zh-CN.md](design/harness.zh-CN.md),然后阅读其中引用的 ADR |
| 贡献代码 | [../CONTRIBUTING.zh-CN.md](../CONTRIBUTING.zh-CN.md) → [tdd/README.md](tdd/README.md) → [TASKS.md](TASKS.md) |

## 各部分的内容

### `research/`:解读论文

用我们自己的话逐节解读论文(arXiv 2611.34911v1)的笔记:定义、引理、算法和常数,
它们之间的依赖关系,以及实现时需要注意的地方。
论文本身不存放在仓库中;运行 `make fetch-paper`
即可在本地阅读。`l.284` 这样的行号指的是该脚本提取出的文本中的行号。

- **读者:** 实现或评审论文组件的人,以及想核实我们对论文所作论断的
  人。
- **索引和阅读顺序:** [research/README.zh-CN.md](research/README.zh-CN.md)。
- **最重要的笔记:** [research/thresholds.zh-CN.md](research/thresholds.zh-CN.md):论文的各个构造从多大的规模
  开始生效,以及哪些常数影响正确性、哪些只影响
  运行时间。
- **相关工作:** [research/prior_work_and_oss.zh-CN.md](research/prior_work_and_oss.zh-CN.md):相关
  算法和现有的开源实现,附许可证信息。

| 笔记 | 范围 | 其他语言 |
|---|---|---|
| [01_preliminaries_primitives.zh-CN.md](research/01_preliminaries_primitives.zh-CN.md) | Sec 1–3 | [English](research/01_preliminaries_primitives.md) · [日本語](research/01_preliminaries_primitives.ja.md) |
| [02_ordered_hierarchy_local.zh-CN.md](research/02_ordered_hierarchy_local.zh-CN.md) | Sec 4–5 | [English](research/02_ordered_hierarchy_local.md) · [日本語](research/02_ordered_hierarchy_local.ja.md) |
| [03_pivots_aux_outer.zh-CN.md](research/03_pivots_aux_outer.zh-CN.md) | Sec 6–8 | [English](research/03_pivots_aux_outer.md) · [日本語](research/03_pivots_aux_outer.ja.md) |
| [04_outer_scales_pipeline.zh-CN.md](research/04_outer_scales_pipeline.zh-CN.md) | Sec 8.2–8.3 | [English](research/04_outer_scales_pipeline.md) · [日本語](research/04_outer_scales_pipeline.ja.md) |
| [thresholds.zh-CN.md](research/thresholds.zh-CN.md) | 阈值与常数 | [English](research/thresholds.md) · [日本語](research/thresholds.ja.md) |
| [prior_work_and_oss.zh-CN.md](research/prior_work_and_oss.zh-CN.md) | 相关工作与现有的开源实现 | [English](research/prior_work_and_oss.md) · [日本語](research/prior_work_and_oss.ja.md) |
| [open-questions.zh-CN.md](research/open-questions.zh-CN.md) | 整篇论文中的含糊之处(`Q-<n>`) | [English](research/open-questions.md) · [日本語](research/open-questions.ja.md) |

### `PAPER_MAPPING.md`:论文 ↔ 代码

论文中的每个定义、引理、算法和关键常数各占一行,列出实现它的模块、对应的测试、
所属模式(A 或 B)和状态(TODO、RED、GREEN、VERIFIED、
DEVIATES)。文件中还列出了与论文的每一处**偏差**(`D-<n>`)。修改 `src/paper/` 或
`src/experimental/paper_experimental/` 之前请先阅读它,并在每次修改时同步更新。

### `design/`:代码如何构建

不直接取自论文的那些部分的设计文档。

| 文档 | 主题 | 其他语言 |
|---|---|---|
| [graph_library.zh-CN.md](design/graph_library.zh-CN.md) | 图的表示、文本格式、可复现的生成器、`sssp_gen` | [English](design/graph_library.md) · [日本語](design/graph_library.ja.md) |
| [baselines.zh-CN.md](design/baselines.zh-CN.md) | Dijkstra 各变体与堆、平局处理、操作计数器 | [English](design/baselines.md) · [日本語](design/baselines.ja.md) |
| [numerics.zh-CN.md](design/numerics.zh-CN.md) | 比较–加法模型与 IEEE-754 `double` 的区别;`double` 结果使用的容差及其依据 | [English](design/numerics.md) · [日本語](design/numerics.ja.md) |
| [benchmark_protocol.zh-CN.md](design/benchmark_protocol.zh-CN.md) | 基准测试的执行方式:构建、重复次数、计时范围、验证、统计、测试套件 | [English](design/benchmark_protocol.md) · [日本語](design/benchmark_protocol.ja.md) |
| [benchmark_schema.zh-CN.md](design/benchmark_schema.zh-CN.md) | 基准测试结果记录的格式 | [English](design/benchmark_schema.md) · [日本語](design/benchmark_schema.ja.md) |
| [benchmark_runner_cli.zh-CN.md](design/benchmark_runner_cli.zh-CN.md) | C++ 基准测试运行器的命令行接口 | [English](design/benchmark_runner_cli.md) · [日本語](design/benchmark_runner_cli.ja.md) |
| [ci.zh-CN.md](design/ci.zh-CN.md) | GitHub Actions 工作流(包括分片)和环境准备脚本 | [English](design/ci.md) · [日本語](design/ci.ja.md) |
| [harness.zh-CN.md](design/harness.zh-CN.md) | 开发辅助环境(harness):Claude Code 的 hooks 和 `scripts/tdd.py` | [English](design/harness.md) · [日本語](design/harness.ja.md) |

- **读者:** 修改相应部分的贡献者,以及评审者。

### `adr/`:决策记录

架构决策记录(Architecture Decision Records):每个会约束后续工作的决策各写成一个简短的文件,
说明其背景和影响。决策从不被直接删改,而是由新的 ADR 取代。索引
见 [adr/README.zh-CN.md](adr/README.zh-CN.md)([English](adr/README.md) · [日本語](adr/README.ja.md));
每个 ADR 旁边都有对应的 `.ja.md` 和 `.zh-CN.md` 版本。建议先读
[0003](adr/0003-three-implementation-modes.zh-CN.md)(三种模式)和
[0008](adr/0008-mode-a-outer-base-case-variants.zh-CN.md)(忠实于论文的基础情形)。

- **读者:** 在提出修改之前想知道"为什么要这样做"的任何人。

### `reviews/`:独立的正确性评审

由没有参与编写被评审代码的评审者撰写的报告。每份报告针对一组模式 A 组件,用专为评审编写的
oracle 尝试攻破它们,并逐项记录结论。发现的
缺陷会被转为 [TASKS.md](TASKS.md) 中的任务。

| 报告 | 范围 | 总体结论 |
|---|---|---|
| [P4-REVIEW-hierarchy.md](reviews/P4-REVIEW-hierarchy.md) | Sec 4:有序层次结构及其求值 | FAIL(`double` 距离错误,以及一条 `uint64_t` 的 origin 规则;修复进行中) |
| [P4-REVIEW-local.md](reviews/P4-REVIEW-local.md) | Sec 5:局部层次结构 | FAIL(在合法输入上于 2^62 附近抛出 `overflow_error`) |
| [P4-REVIEW-owner-model.md](reviews/P4-REVIEW-owner-model.md) | Sec 2–3 与 6–7:模型、基础原语、枢纽点、owner 距离 | FAIL(一处违反溢出约定;未发现错误的值) |
| [P4-REVIEW-outer.md](reviews/P4-REVIEW-outer.md) | Sec 8 的各组件与公共入口 | 公共入口和基础情形路径为 PASS |

- **读者:** 想知道实现在多大程度上可信的任何人。
- 每次评审都基于报告中注明的某个固定提交;之后的修复在
  [TASKS.md](TASKS.md) 中跟踪。

### `TASKS.md` 与 `PROGRESS.md`:进度跟踪

- [TASKS.md](TASKS.md) 是唯一的工作项列表:ID、优先级、状态、依赖、
  验收标准、测试证据和完成时的提交。
- [PROGRESS.md](PROGRESS.md) 是简短的现状快照:当前阶段、CI 状态、未完成的分支、
  已知问题和接下来的任务。恢复工作时请先读它。

这两个文件由负责协调的维护者维护;其他贡献者提出修改建议,
而不是并行地直接编辑。

### `tdd/` 与 `TDD_LOG.md`:测试先行的证据

每个功能或缺陷修复都有一个任务文件 `tdd/tasks/<ID>.json`,记录失败的测试运行
(RED)、通过的运行(GREEN)和重构后的运行,包括命令、退出码和输出。
格式见 [tdd/README.md](tdd/README.md)。`TDD_LOG.md` 是由 `scripts/tdd.py log`
根据这些文件生成的日志,不要手工编辑。

- **读者:** 想确认某个改动确实是测试先行的评审者。

### `reports/`:结果

[reports/reproduction.zh-CN.md](reports/reproduction.zh-CN.md) 是当前已完成的复现报告,
记录复现范围、偏差、评审结论与实测研究。当前评估在前,旧草稿明确归档;
归档中的待办状态不是当前状态。标准套件32个组合的收集与重新审计已完成：计划、尝试、结束均为3456个进程，3130完整、326失败（6000MiB虚拟地址空间上限下262次exit 5分配失败、64次exit 124进程timeout），部分、中断及缺失均为0；64项显式规模排除另计。原始[Actions run 46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109)的report job因hosted runner通信中断而失败，原因尚未确定，未生成report工件。复用相同32个原始工件的仅分析[46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251)已在`de5ef23`成功，同一源码的完整CI及sanitizer也成功。[完整分析包](../results/summary/standard/analysis/README.zh-CN.md)保留全部七份已计算CSV、来源及已检查图。
[reports/scaling.zh-CN.md](reports/scaling.zh-CN.md) 记录组合范围、进程核对与拟合条件;
[reports/correctness-review.zh-CN.md](reports/correctness-review.zh-CN.md) 记录修复、
已接受的 95.15% 唯一行覆盖率与剩余评审限制。[范围限定的独立 AGENT 评审](reviews/P4-REVIEW-outer-mode-b-20261202.md)在有限外层/模式 B/D-35/D-36范围内通过，完整 CI 与 sanitizer 门禁均已成功；这不是人工评审或全输入证明。实测数字必须来自保存的运行。

## 语言

| 文档 | English | 日本語 | 简体中文 |
|---|---|---|---|
| 顶层 README | [README.md](../README.md) | [README.ja.md](../README.ja.md) | [README.zh-CN.md](../README.zh-CN.md) |
| 本导读 | [README.md](README.md) | [README.ja.md](README.ja.md) | [README.zh-CN.md](README.zh-CN.md) |
| 贡献指南 | [CONTRIBUTING.md](../CONTRIBUTING.md) | [CONTRIBUTING.ja.md](../CONTRIBUTING.ja.md) | [CONTRIBUTING.zh-CN.md](../CONTRIBUTING.zh-CN.md) |
| 研究笔记(索引) | [research/README.md](research/README.md) | [research/README.ja.md](research/README.ja.md) | [research/README.zh-CN.md](research/README.zh-CN.md) |
| 论文 ↔ 代码对应表 | [PAPER_MAPPING.md](PAPER_MAPPING.md) | [PAPER_MAPPING.ja.md](PAPER_MAPPING.ja.md) | 暂无 |
| 决策记录(索引) | [adr/README.md](adr/README.md) | [adr/README.ja.md](adr/README.ja.md) | [adr/README.zh-CN.md](adr/README.zh-CN.md) |
| 设计文档 | [design/](design/) | 见上表 | 见上表 |
| 复现报告 | [reports/reproduction.md](reports/reproduction.md) | [reports/reproduction.ja.md](reports/reproduction.ja.md) | [reports/reproduction.zh-CN.md](reports/reproduction.zh-CN.md) |
| 正确性依据 | [reports/correctness-review.md](reports/correctness-review.md) | [reports/correctness-review.ja.md](reports/correctness-review.ja.md) | [reports/correctness-review.zh-CN.md](reports/correctness-review.zh-CN.md) |
| 规模研究 | [reports/scaling.md](reports/scaling.md) | [reports/scaling.ja.md](reports/scaling.ja.md) | [reports/scaling.zh-CN.md](reports/scaling.zh-CN.md) |
| 原评审报告、`TASKS.md`、`PROGRESS.md`、`TDD_LOG.md`、`tdd/README.md` | 仅英文 | — | — |

## 约定

- 引用论文时使用节号、引理编号、算法编号和行号,绝不大段摘录原文。
- 测量值与估计值绝不混用;凡是未测量的内容一律
  写作"未测量"。
- 不写本地绝对路径或个人信息:这是一个公开仓库。发布修改之前
  请运行 `make public-safety`。
