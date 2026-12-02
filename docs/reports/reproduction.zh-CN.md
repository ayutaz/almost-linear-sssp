# 复现报告

[English](reproduction.md) | [日本語](reproduction.ja.md) | **简体中文**

## P8后续调查（2026-12-03）

P8修复及有限范围的模型与输入契约验证见[限定结果报告](p8-results.zh-CN.md)。预注册主实验及最终CI/sanitizer均已在GitHub Actions上成功：主实验480个进程全部完成，失败与缺失均为0。已接受的pilot及百万顶点失败4例单独保留。一般实数正确性、终止性及完整期望工作量账本仍未解决，尚未确立论文完整复现。

## 既有标准实验评估（2026-12-02，分析完成）

计划中的原点/calendar、向外舍入double gap（D-35）及uint64宽缩放键（D-36）修复均已
合入本地。实测正确性证据及限制见[正确性记录](correctness-review.zh-CN.md)。合并2c44d5d
通过 ci 46726448088 / sanitizer 46726454516；真实工具修复2cf8ceb通过 ci 46733989041 /
sanitizer 46733996187，C++/build输入一致。Debug Python为988通过/2项条件跳过，Release
互操作为104通过/无跳过。

| Mode | 当前行为 | 结果能说明的范围 |
|---|---|---|
| A | 可行输入上的 `paper-faithful` 使用有记录的扫描基本情形，`paper-faithful-d1` 使用D-1 heap变体 | 基本情形及预处理/树恢复开销；这些规模不可达外层构造 |
| B | `paper-experimental` 已注册Q-03的4个命名设置与solver seed记录，改变阈值执行共享构造 | 对应设置及接受输入的结果；拒绝输入不替换为参照解 |
| C | `practical-local` 为uint64注册，记录direct/trivial fallback | 不主张论文复杂度的实用算法 |
| Baselines | 计时4种Dijkstra，Bellman–Ford保留为oracle | 独立比较，不替代未实现的论文组件 |

### 实现与验证范围

当前[对应表](../PAPER_MAPPING.md)的 92 个组件行保留如下分类,不含单独的 16 行阈值表,
TODO 为 0 行。VERIFIED 表示已有独立 oracle 与性质检查记录,仍保留各行的范围与偏差。
其中两个 VERIFIED 行仅覆盖基础分支。GREEN 不仅表示存在未修复反例,也记录尚不足的验证与数值/模型限制。
这些计数不是置信度百分比,也不是定理证明。

| 范围 | 行数 | VERIFIED | GREEN | DEVIATES |
|---|---:|---:|---:|---:|
| Sec 1–2 | 6 | 1 | 5 | 0 |
| Sec 3 | 15 | 8 | 7 | 0 |
| Sec 4 | 11 | 0 | 11 | 0 |
| Sec 5 | 23 | 18 | 5 | 0 |
| Sec 6 | 12 | 7 | 5 | 0 |
| Sec 7 | 13 | 13 | 0 | 0 |
| Sec 8 | 12 | 6 | 5 | 1 |
| **总计** | **92** | **53** | **38** | **1** |

D 台账与这些状态计数分开。新增 D-35 对 double gap 向外舍入,消除已记录的低估反例,
但可能增加评价器工作量。D-36 在有效 AuxGraph 边界将 uint64 的辅助 calendar/outer 坐标保留为 UInt128,
增加重建工作与存储,上游表示限制仍存在。二者都是 opaque-real 模型之外的数值表示。
D-1 改变模式 A heap 变体的基础情形上界,模式 B 改变阈值;这些观测不能证明原论文的定理。
修复检查与开放问题见[当前正确性依据](correctness-review.zh-CN.md)。

### 标准测量

标准Actions [46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109)
在门禁通过的精确源码2cf8ceb完成全部32个测量job；随后report job因hosted runner通信中断而失败。计划范围为8类图、3种可变整数权分布及2类图的内置权重，
共32条不同family/weight/degree曲线。名义规模为100、1000、10000、100000、1000000。
计划、尝试、结束均为3456个进程，3130完整、326失败（6000MiB虚拟地址空间上限下262个exit 5分配失败、64个exit 124进程timeout）。
部分、中断及缺失均为0。64项显式规模排除另计。workflow每进程上限120秒/6000MiB，失败和不完整进程仍保留在清单。

计时使用diagnostics OFF的Release：每个源warm-up 1次、5次试验，共2个源。操作数来自
独立diagnostics ON构建，每源3次。图生成及验证在solver时间之外，end-to-end包含solver
预处理与树阶段。参照runner使用binary-heap Dijkstra及精确整数最短路树证书；独立
Bellman–Ford/有理数测试证据分别记录。名义10个时间样本低于尾部统计的20样本标准，p95仅作
描述值。时间以solver RNG seed 1为条件，并非跨随机seed的期望运行时间实验。

全部标准数据的分析已完成。仅分析的[run 46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251)、attempt 1使用分析源码 `de5ef23119964345ef75ea0ceb362b5e563aa913`，重新审计测量源码 `2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c` / run 46740690109 / attempt 1的原始32个工件。没有重新测量或混合attempt。32份新清单与原始内容一致；已核对检查过的二进制ZIP、tar、成员及内部六个文件的hash，重分析中未执行二进制。

[规模分析报告](scaling.zh-CN.md)现已列出实际观察、模型系数、不确定性及明确拒绝的拟合。全部七份已计算CSV完整保存在[分析包](../../results/summary/standard/analysis/README.zh-CN.md)，保持原字节hash、列、逻辑行及引号内换行。bootstrap仍为10000次、seed 20261127。事先选定的ER/constant/d4比较包含全部11种设置。两个小阈值Mode B设置仅有三个完整计时规模，因此拒绝时间拟合；没有用诊断侧的四个规模填补Release观察。

这些是以graph seed 1、solver seed 1为条件的GitHub共享VM探索性观察，不支持专用机器性能决策或期望时间定理主张。可行规模下Mode A测量的仍是base case，Mode B改变了阈值。结果同时列出逐原因fallback量及原图、收缩后分母。

原report job 143117586614在runner通信中断后失败，原因仍未知。首次重分析46792118142也在审计或分析前因启动时 `ModuleNotFoundError: bench` 失败；两次失败均保留。修正后的分析源码通过170项相关portable测试、完整CI 46792835194、sanitizer 46792839352及实际重分析，已在 `a94ae65`合并。[独立智能体契约评审](../../results/summary/standard/analysis/contract-review.json)仅覆盖分析与重放正确性，不代表人工评审、科学性能认证或定理证明。

### 验证与评审

coverage 68277c2 / 46743115824通过全部1650项CTest，接受src/paper唯一可执行行
10791中10268（95.15%），保留523未命中行。完整映射均计入分母，实测profile未包含的额外
paper行数为零。214项全局hash警告不隐藏。见
[遗漏与来源](correctness-review.zh-CN.md#已接受的唯一源码行覆盖率)。非dyadic double的拒绝、
数值/model偏差、outer t=1等限制保留在[问题台账](../research/open-questions.zh-CN.md)。
另一份[独立智能体评审](../reviews/P4-REVIEW-outer-mode-b-20261202.md)在固定源码
`eb0ae581dd6dc2228fa3c6c03cdbb53f39f4a9e0`上，对完整Sec 8.2/8.3、Q-03四设置和D-35/D-36
记录有限范围的PASS。任务46779867270的原测试11/11、恢复后11/11均成功，实际编译的4/4变异
均被检出并恢复原hash。同一源码的ci46779866161（8个job）和sanitizer46779870205（4个job）
均成功，已在f1bd2b0合入验证源码。此前2/4、3/4尝试仍作为变异检查失败保留在专门报告。
这是智能体评审，不是人工评审或全输入证明。历史评审结论仍对应原始快照。

### 初期曲线检查点（历史记录）

`ba--constant--d16`，源码2cf8ceb / run 46740690109 / artifact 15542291977：
计划、尝试、结束均为108个进程，98完整、10内存限制失败，部分/中断/缺失为零。百万顶点
扫描版的2项显式排除另计。审计数据包含882条成功记录（含warm-up）与10条无计时失败；
可用非warm-up观测为490项计时、294项诊断。全部11种算法/设置的两构建均有至少4个规模，
包括100–100000。这不代表32曲线研究已完成，也不是拟合结果。

n=1000000时，practical-local与Mode B四设置在两构建均因`ulimit -v`的6000MiB虚拟地址
空间上限失败。这不是peak RSS测量，也不证明solver本身的必需内存。VM报告AMD EPYC 7763、
4 logical / 2 physical cores、Ubuntu 26.04.1 LTS / Linux 7.0.0-1020-azure。
电源/热限制字段未知。archive源码/clean标记与6项构建文件hash均已核对。

### 全部曲线的进程清单检查点

[组合 manifest](../../results/summary/standard/cohort.json) 已确认同一 source/run/attempt 的
32 条曲线全部收集：计划、尝试、结束均为 3456 个进程,3130 完整、326 失败
（虚拟地址上限下的 exit 5 分配失败 262 个,exit 124 timeout 64 个）,部分/中断/缺失为零。
64 项显式规模排除另计。原始重审通过，但report job随后失败；这些是进程与执行计数记录,不是已拟合的计时。

各 inventory 保持工件成员原始字节,并记录 SHA256 与 archive ID/hash。
32 条曲线的 ZIP digest 均与 GitHub 公布值一致,保存的 inventory 字节也完全一致。
[binary manifest](../../results/summary/standard/binary-manifest.json) 保留六项已检查文件的 hash;
六项均在已保存归档中独立复核,没有在本地执行二进制。
另行计算的结果见已完成的[规模分析报告](scaling.zh-CN.md)。

## 保留的草稿与中间检查点

以下保留原6a54f66快照和后续检查点备注；待办状态与空结果表描述当时快照。当前状态以上述
评估为准，快照正文保持不变。

## 2026-11-30 快照之后的重要变化

截至 2026-12-02，原点饱和修复 (382fe33，验证 cb795f8；ci 46668717385 / sanitizer 46668724620) 和日历辅助量溢出修复 (b80166f，验证 e2f2f61；ci 46669499057 / sanitizer 46669507887) 已进入远程 main e7c63e8。double gap 舍入修复 (46f8f18，验证 a9560bd) 通过包括 600 次精确参考求值在内的 26 项目标检查、完整 ci 46681686728 和 sanitizer 46681696574，已合入本地 main 2e2fe4e (D-35，ADR 0009)。合并后 main 的发布及验证仍待完成。Alg 7/8 的宽缩放键尚未完成；128-bit 基础处理 64cbc25 通过目标 134 项及完整 ci 46684272252 / sanitizer 46684279426，已在本地 cbc6630 合并。测量准备 132a679 通过 ci 46672965164 和 sanitizer 46672974662，已在本地合并。Mode B 工作版 e0c84b4 通过 95 项目标检查 (4 设置、全部生成器、20 个 solver seeds、两种权重、簇与原有 Q-63/64 检查)；扩展测试 ddb6b3e 通过完整 ci 46691984229 和 sanitizer 46691992397，已合入本地 7ac801d；临时缺陷检出 3/3。PL-10 为 134 次已验证返回与 6 次拒绝，不计为 140 次成功。下文保留旧快照。标准基准仍未测量；smoke 46680753730 仅验证流程。按用户要求，后续计时将标为 GitHub Actions 共享 VM 上的探索性观测，不作为专用机器性能或理论证据。

目标检查续报 (完整门控待完成)：42383f2 / Actions 46707103402 通过 12 项宽键及范围检查，包括可表示的 2^62 路径、PL-7/PL-11 和真正物理距离溢出的拒绝。f7a91f7 / Actions 46707293822 检查 395 个候选，其中 300 个含实际 unaligned 块，每候选 3 个源，共完成 1,185 次精确距离和树检查。精确 P=1 路径名用于隔离 Sec 8.2，不是 NameRoutes 随机搜索试验。检出评价器和父节点缺陷 2/2，并恢复原源码哈希。double 的严格精确参考在 600 次求值、13,096 个顶点求值中观察最大相对误差 4.39043e-16，基于跳数的容差不变。Mode B 基准注册 (79087f9，ci 46707632965 / sanitizer 46707639532) 与覆盖率计数准备 (7002050，ci 46704429788 / sanitizer 46704437143) 已通过完整门控并合入本地。标准计时及最终项目覆盖率仍未测量。

SC-14 完成：f7a91f7 通过完整 ci 46708286668 与 sanitizer 46708293153，已合入本地 c0f9abf。上文仅目标检查的措辞是早期检查点；合并源码验证与最终覆盖率单独处理。

宽键完成：d328081 在46718600103的两个阶段均通过55项，完整 ci 46718598483 与 sanitizer 46718603875 通过，已合入本地747e769。在有效 AuxGraph 的 uint64 边界，从 T' 原边重建精确 R，使用 UInt128 键和坐标保留 scaled J 与元数据到 Sec 8 (D-36 / ADR 0010)，替代原 D-20 整数日历限制。上游 projected routing 限制与 double 拒绝条件仍为限制；合并源码验证、最终覆盖率和标准计时待完成。

**状态：任务 P6-REPORT 的草稿。** 结构和已确定的内容已经写好；所有测量结果都是
`not measured`(未测量)。本报告中没有任何估计值。

对象：`main` 的 6a54f66(2026-11-30)，这也是最后一次代码变更；撰写时该次 push 的 CI 仍在运行。
来源：`docs/PAPER_MAPPING.md`(Status 列和 D 表)、
`docs/research/open-questions.md`、`docs/TASKS.md`、`docs/PROGRESS.md`、`docs/reviews/`、
`docs/design/benchmark_protocol.md`。下面的状态抄自 `PAPER_MAPPING.md`；状态变化时，重新生成受影响的
节。只存在于任务分支上的工作不是本报告的结果；它们只在 7.3 中列出状态。

## 1. 对象

- 论文："Linear Single-Source Shortest Path, Almost"(Gholami, Hajiaghayi)，arXiv:2611.34911，**仅 v1**。
  范围：边权为有限非负实数的无向图上的 SSSP；声称的期望时间为 O(m + n log log log n)。
  如果出现更新的版本，在遵循它之前需要一份 ADR。
- 论文不可再分发(arXiv 非独占许可，ADR 0005)，不在仓库中。本报告只用节、引理、算法和行号
  (本地文本提取的 `l.NNN`)指代论文，不引用任何段落。
- 本项目以三种模式实现该算法(ADR 0003，2.1 节)。基线(Dijkstra 系列、Bellman–Ford oracle)在
  `src/baseline/`。
- **论文的所有组件，包括外层构造(Algorithm 8 l.8–17)，都已在 `main` 上**(P3-OUTER-PIPELINE)。
  但在论文自己的常数下，外层构造永远不会被执行：外层阈值 N > L_N^64 对所有 N < 2^64 都不成立，
  因此 Mode A 总是进入有记录的基本情形(Algorithm 8 l.4–7)。外层构造只在降低了阈值的 Mode B
  (D-7)中运行。见第 5 节。

## 2. 复现了什么

### 2.1 各模式及其运行内容

| 模式 | 目录 | 内容 | 外层构造(Alg 8 l.8–17) | 基准测试名称 |
|---|---|---|---|---|
| A，paper-faithful | `src/paper/` | 只实现论文的步骤，使用论文的阈值和常数。偏差均有记录(第 3 节) | 已实现，并以论文的常数接入(Q-04)，但 N < 2^64 时不会到达；每次调用都进入基本情形并记录 `FallbackRecord` | `paper-faithful`(扫描版基本情形)、`paper-faithful-d1`(D-1，二叉堆版基本情形) |
| B，paper-experimental | `src/experimental/paper_experimental/` | 与 Mode A 相同的共享代码(只有一份实现，Q-04)，通过 `PaperParams` 改变只影响时间的常数：阈值和分隔规模(D-7)、NameRoutes 的系数(D-17)、重试上限(D-10)。局部变体 D-8 和 D-11。影响正确性的常数不能改变 | 通过 `PaperParams` 强制时运行。Q-03 的命名阈值组合(`q03_threshold_settings`，P5-EXP-THRESHOLDS)使外层构造和局部 radial 构造在可行规模上运行；所走的分支记录在 Diagnostics 中(`mode_b.branch.*`、`mode_b.local.*`)。无法确立正确性的输入算作失败；不用其他搜索替代 | `paper-experimental` 是模式定义中的保留名；在 `main` 的基准测试 runner 中**未注册** |
| C，practical-optimized | `src/experimental/practical/` | `practical-local`(`practical::local_sssp`)：建立在局部层次结构和 Evaluate 之上的实用 SSSP。不是论文的算法；没有外层构造，也不声称 Theorem 1 的复杂度 | 无 | `practical-local`(runner 中仅 uint64) |

Mode B 的结果不是"论文算法"的结果：D-7 改变了阈值，在 D-7 下线性的主张不再成立
(`PAPER_MAPPING.md` 的 D-7)。Mode C 包含论文中没有的步骤。本报告不把两者称为论文的复现。

### 2.2 组件概要

状态术语(来自 `PAPER_MAPPING.md`)：VERIFIED = 与独立 oracle 的差分测试(对完整 SSSP 还要做最短路径树
验证)，组件还需性质测试；GREEN = 单元测试通过，但未满足 VERIFIED 的条件(有时是因为已知缺陷，见
2.3)；DEVIATES = 在有记录的偏差下实现；TODO = 未实现。"Mode" 是包含该组件的模式("A, B" =
Mode A 与 Mode B 共享，ADR 0003)。

2.5 中 92 行的合计：VERIFIED 53(含 2 行 "base branch only")、GREEN 38、DEVIATES 1、TODO 0。
阈值表(`PAPER_MAPPING.md` 第 2 节)不在 2.5 中重复，而在下表的最后一行计数：共 16 行，包括
P5-EXP-THRESHOLDS 中加入的 Mode B 阈值设置行(GREEN)。16 行中有 1 行状态是分开的(fib_heap 为
GREEN，mst、forest_queries、split_findmin 为 VERIFIED)，不计入这两列。

| 节 | 行数 | VERIFIED | GREEN | DEVIATES |
|---|---|---|---|---|
| Sec 1–2 | 6 | 1(base branch only) | 5 | 0 |
| Sec 3 | 15 | 8 | 7 | 0 |
| Sec 4 | 11 | 0 | 11 | 0 |
| Sec 5 | 23 | 18 | 5 | 0 |
| Sec 6 | 12 | 7 | 5 | 0 |
| Sec 7 | 13 | 13 | 0 | 0 |
| Sec 8 | 12 | 6(其中 1 行 base branch only) | 5 | 1 |
| 阈值表(`PAPER_MAPPING.md` 第 2 节) | 16 | 2 | 13 | 0 |

独立审查(结论按审查者的记录；修复之后没有重新审查)：

| 节 | 审查报告 | 审查结论 | 发现的问题在 `main` 上的处理 |
|---|---|---|---|
| Sec 1–2 | 无 | 不适用 | Sec 2 的条目由下面的 owner-model 审查覆盖 |
| Sec 3 | `docs/reviews/P4-REVIEW-owner-model.md` | FAIL(一处契约违反，未发现错误值) | 见 Sec 6–7 行 |
| Sec 4 | `docs/reviews/P4-REVIEW-hierarchy.md` | FAIL | F-1(double 间隙，距离错误)和 F-4(uint64 原点规则，有效输入上抛出 `logic_error`)未解决；F-2 和 F-3(仅无效输入)已在 P3-NORMALIZE-INVALID 中修复 |
| Sec 5 | `docs/reviews/P4-REVIEW-local.md` | FAIL | 反例 1(`overflow_error`)：Q-83 已决定，已在 P3-EVAL-RANGE-COPIES 中修复(`main` 的 e031252)。反例 2(double 的 Evaluate 低于真实距离)：P3-EVAL-DOUBLE-ROUNDING 尚未开始 |
| Sec 6–7 | `docs/reviews/P4-REVIEW-owner-model.md` | FAIL(同一报告) | F-1(D-20 日历在声明的范围内抛出异常)：修复 P3-CALENDAR-SCALE-OVERFLOW 不在 `main` 上。F-2：由 Q-81 决定。F-3(double 半径判定)：已在 P3-ESTIMATE-RADIUS-DOUBLE 中修复 |
| Sec 8 | `docs/reviews/P4-REVIEW-outer.md` | 公共入口和基本情形路径 PASS(在 552b3de 上审查) | 条目 10 和 12(Sec 8.1 的 double 删除判定)已在 P3-OUTER-DELETE-DOUBLE 中修复；条目 16 即 Q-82。外层流水线(Alg 8 l.8–17)和 Sec 8.2 的组装不在审查范围内，尚未独立审查 |

### 2.3 有已知缺陷的组件(GREEN)

| 组件 | 缺陷 | 任务 |
|---|---|---|
| Sec 4.2，Lemma 4.4 与 Lemma 4.5 | double 间隙的舍入导致距离错误(P4-REVIEW-hierarchy F-1) | P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3(l.781–832)槽位、期限、run | uint64 饱和后的原点比较在有效输入上抛出 `std::logic_error`(P4-REVIEW-hierarchy F-4) | P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3，Algorithm 2 Scan | 被怀疑是 P4-REVIEW-local 反例 2 中 double 错误的来源(根因待确认)；F-4 | P3-EVAL-DOUBLE-ROUNDING、P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3，Algorithm 3 Evaluate | 全精度 double 下返回错误值(低于真实距离)(P4-REVIEW-local 反例 2)；F-4。因这两项，该行仍为 GREEN。(反例 1，即所有 d[u]+w 都能表示时范围外的状态副本仍抛出 `overflow_error`(Q-83)，已在 `main` 的 e031252 中修复) | P3-EVAL-DOUBLE-ROUNDING、P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3，Lemma 4.6 | double 间隙的舍入导致距离错误(F-1) | P3-EVAL-DOUBLE-ROUNDING |
| Sec 8.2 与 Lemma 8.4 | 未对齐的输入上未做端到端的距离检查(Q-79，Open) | P4-SC14-UNALIGNED |
| Sec 8.3，Algorithm 8 l.8–17 外层构造 | 距离能表示的输入上，D-20 仍因日历的辅助量抛出异常(最小反例：一条 2^55 的边，b = 3)，违反溢出规则(Q-85) | P3-CALENDAR-SCALE-OVERFLOW；max R ≥ 2^56 时为 P3-WIDE-SCALED-KEYS |

已知的错误值只出现在 `double` 上(Sec 4)。uint64 上没有发现错误值；那里的缺陷是有效输入上的异常。
其余 GREEN 行没有已知缺陷，原因见 2.5 的最后一列。

### 2.4 上一版草稿之后进入 `main` 的内容

| 任务 | 论文位置 | 变更 | 对状态的影响 | `docs/TASKS.md` 中的任务状态 |
|---|---|---|---|---|
| P3-OUTER-PIPELINE | Alg 8 l.8–17 | 外层构造 `outer_construction`(`src/paper/outer/shortest_paths`)；Mode A 以论文常数接入(不可到达)，Mode B 通过 `PaperParams` 强制；差分测试 PL-4–PL-11 对照 Bellman–Ford 和基线 Dijkstra | TODO → GREEN(D-20，见 2.3) | DONE(b9a3f76；ci 45979821820 与 sanitizer 45979821739 通过) |
| P4-SANITIZER | — | 在 sanitizer preset 下运行全部测试，包括 Mode B 强制外层的测试 `tests/differential/paper_experimental/test_outer_forced_vs_dijkstra.cpp` | — | DONE(b9a3f76 上的 sanitizer 45979821739：成功) |
| P3-OUTER-DELETE-DOUBLE | Sec 8.1 l.1967 | double 的删除判定改为精确(无误差展开)，不再抛出 `overflow_error`；D-32 | Sec 8.1 与 Lemma 8.1：GREEN → VERIFIED | DONE(09d7e58；`main` 8133b84：ci 46333107912、sanitizer 46333107955 通过) |
| P3-ESTIMATE-RADIUS-DOUBLE | Sec 6.2，Alg 6 | double 半径判定以(值, 指数)对保存 2 的幂倍数；uint64 在达到 2^64 时抛出异常(Q-81)由测试固定 | Estimate 仍为 VERIFIED | DONE(2d65d96；`main` 8133b84：ci 46333107912、sanitizer 46333107955 通过) |
| P3-NORMALIZE-INVALID | Sec 4.1，Def 4.1 l.656 | `normalize` 以 `std::invalid_argument` 拒绝无效的弧长和链接长度；D-33、D-34；新增 Q-90、Q-91 | Lemma 4.3 仍为 GREEN | DONE(8133b84；ci 46333107912、sanitizer 46333107955 通过) |
| P4-PROPERTY-EVAL | Sec 4.3 | 以固定种子的性质测试检查 Evaluate 的不变式 I1–I8，带收缩和 Scan 顺序检查(`tests/property/paper/test_evaluate_invariants_property.cpp`) | Sec 4 的行仍为 GREEN(2.3 的缺陷) | DONE(d0bd0cf；`main` 8133b84：ci 46333107912、sanitizer 46333107955 通过) |
| P5-EXP-THRESHOLDS | Sec 2 l.286、Alg 4 l.2、Alg 8 l.4、Sec 5.4 l.1206(Mode B) | Q-03 的命名阈值组合(`src/experimental/paper_experimental/thresholds.hpp: q03_threshold_settings`)使 Mode B 中的外层构造和局部 radial 构造运行；所走的分支记录在 Diagnostics 中；差分测试 `tests/differential/paper_experimental/test_thresholds_vs_bellman_ford.cpp` 对照 Bellman–Ford 和 `verify_sssp` | 阈值表新增 Mode B 阈值设置行：GREEN(尚无性质测试) | DONE(7214201；push 的 ci 46338916012 成功；sanitizer 证据为分支运行 46333261653) |
| P3-EVAL-RANGE-COPIES | Sec 4.3、Alg 2 l.11、Alg 8 l.15 | 实现 Q-83 和 Q-84：只收到范围外报价的状态副本保持无值；只有当某顶点的所有副本都没有值时才抛出 `overflow_error`；回归测试 `tests/regression/test_evaluate_range_copies.cpp`(`20261127-evaluate-range-copies`) | Evaluate 仍为 GREEN(double 舍入和原点饱和仍在) | IN_PROGRESS(已在 e031252 合并；等待 `main` push 6a54f66 的 CI) |
| P4-PROPERTY-OUTER | Sec 8.1、Lemma 8.1 与 Lemma 8.3 | Lemma 8.1 摆幅的性质测试，以及在小输入上穷举 SCC 相等来检查 Lemma 8.3(`tests/property/paper/test_lemma81_swing_property.cpp`、`tests/property/paper/test_lemma83_exhaustive_property.cpp`)；慢用例拆分为每项不超过 150 秒 | Lemma 8.1 与 Lemma 8.3 仍为 VERIFIED | IN_PROGRESS(已在 6a54f66 合并；等待该次 push 的 CI) |

上一版草稿之后 `PAPER_MAPPING.md` 中的其他变化：Sec 4.3 槽位和 Lemma 4.6 从 VERIFIED 退回 GREEN
(审查发现 F-1、F-4)。

### 2.5 组件表

由 `PAPER_MAPPING.md` 第 1 节的行生成。每行的证据见各小节的"测试"和"审查"行，以及
`docs/PAPER_MAPPING.md` 中该行的全文。最后一列的"未满足"表示：尚未满足 VERIFIED 的条件，且没有
已知缺陷。

#### Sec 1–2 主定理与预备知识

测试：单元、性质、差分(Theorem 1，基本分支)。审查：Sec 2 的条目见 `reviews/P4-REVIEW-owner-model.md`(PASS)。

| 论文条目 | Mode | Status | GREEN 的原因或任务 |
|---|---|---|---|
| Sec 1, Theorem 1 (l.91, proof l.2160) | A | VERIFIED (base branch only) | Mode A 对所有 N < 2^64 都走基本分支 |
| Sec 2, l.284: L_k 与 τ(k) | A | GREEN | 未满足(单元测试) |
| Sec 2, l.286–290: 规模假设 | A, B | GREEN | 未满足(单元测试) |
| Sec 2, l.292–300: 实数计算模型 | A, B | GREEN | 未满足(单元测试) |
| Sec 2, l.301–306: 整数字操作 | A, B | GREEN | 未满足(与暴力参考对照的单元测试) |
| Sec 2, l.307–310: 随机性 | A, B | GREEN | 未满足(单元测试) |

#### Sec 3 基本组件

测试：单元、差分、性质(参考结构写在测试中)。审查：`reviews/P4-REVIEW-owner-model.md`。

| 论文条目 | Mode | Status | GREEN 的原因或任务 |
|---|---|---|---|
| Sec 3.1, Lemma 3.1 (l.336) | A, B | GREEN | 未满足(与标准库参考对照的单元测试) |
| Sec 3.1, Lemma 3.2 (l.351) | A, B | GREEN | 未满足(与 Floyd–Warshall 对照的单元测试) |
| Sec 3.2, Lemma 3.3 (l.409) | A, B | GREEN | 未满足(单元测试) |
| Sec 3.2, Algorithm 1 (l.376) + Lemma 3.4 (l.437) | A, B | GREEN | 未满足(单元测试) |
| Sec 3.2, Lemma 3.5 (l.457) | A, B | VERIFIED |  |
| (补充，01-A12；论文中没有)非连通输入的生成森林 | A(补充) | VERIFIED |  |
| Sec 3.3 / Lemma 3.5 的使用：有序合并事件 | A, B | GREEN | 未满足(与参考对照的单元测试) |
| Alg 4 l.4, Alg 5 l.4, Alg 8 l.5: 每对顶点的最轻边 | A, B | GREEN | 未满足(与 `std::map` 参考对照的单元测试) |
| Sec 3.3, Lemma 3.6 (l.481) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.7 (l.521) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.8 (l.550) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.9 (l.570) | A, B | VERIFIED |  |
| Sec 3.5, Lemma 3.10 (l.592) | A, B | VERIFIED |  |
| Sec 3.5, Lemma 3.11 (l.625) | A, B | VERIFIED |  |
| (测试支持，论文中没有)参考 split–findmin | A(测试支持) | GREEN | 仅用于测试支持 |

#### Sec 4 有序层次结构的求值

测试：单元(手工追踪)、与 Dijkstra / Floyd–Warshall 的差分、性质(I1–I8、Lemma 4.7 的上界)、回归。审查：`reviews/P4-REVIEW-hierarchy.md`(FAIL，见 2.2 和 2.3)。

| 论文条目 | Mode | Status | GREEN 的原因或任务 |
|---|---|---|---|
| Sec 4, Definition 4.1 (l.646) | A, B | GREEN | 未满足(校验器的单元测试) |
| Sec 4, Definition 4.2 (l.659) | A, B | GREEN (validation) | 测试 oracle `protected_states` 不在 `main` 上 |
| (补充)参考层次结构：按阈值的 SCC(02 §2.11) | A(测试支持) | GREEN | 仅用于测试支持 |
| Sec 4.1, Lemma 4.3 (l.674, l.690) | A, B | GREEN | 未满足。输入检查 D-33、D-34(P3-NORMALIZE-INVALID)；Q-90、Q-91 未解决 |
| Sec 4.2, Lemma 4.4 (l.731) | A, B | GREEN | 已知缺陷：double 间隙的舍入(F-1)。任务：P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.2, Lemma 4.5 (l.758) | A, B | GREEN | 已知缺陷：同 Lemma 4.4。任务：P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3 (l.781–832): 槽位、期限、run、补充报价 | A, B | GREEN | 已知缺陷：uint64 饱和后的原点比较(F-4)。任务：P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Algorithm 2 (l.834) Scan | A, B | GREEN | 被怀疑是 double 错误的来源(反例 2)；F-4。任务：P3-EVAL-DOUBLE-ROUNDING、P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Algorithm 3 (l.866) Evaluate | A, B | GREEN | 已知缺陷：double 错误值(反例 2)、F-4。因这两项仍为 GREEN；范围外的副本(Q-83)已在 e031252 中修复。任务：P3-EVAL-DOUBLE-ROUNDING、P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Lemma 4.6 (l.885) | A, B | GREEN | 已知缺陷：double 间隙的舍入(F-1)。任务：P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3, Lemma 4.7 (l.922) | A, B | GREEN | 未满足(统计了工作量，未测量运行时间) |

#### Sec 5 局部层次结构

测试：单元、差分、性质、回归。审查：`reviews/P4-REVIEW-local.md`(FAIL，见 2.2)。

| 论文条目 | Mode | Status | GREEN 的原因或任务 |
|---|---|---|---|
| Sec 5.1 (l.960), Definition 5.1 (l.975) | A, B(外层使用 b = L^64，Sec 7.1) | VERIFIED |  |
| Sec 5.1, Lemma 5.2 (l.993) | A, B | VERIFIED |  |
| Sec 5.1, Lemma 5.3 (l.1011) | A, B | VERIFIED |  |
| Sec 5.2 (l.1020–1055) 边的分类、壳层、窗口 | A, B(外层使用坐标 J 和 K = 16，Sec 8.1) | GREEN | 未满足 |
| Sec 5.2, Definition 5.4 (l.1056) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.5 (l.1061) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.6 (l.1074) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.7 (l.1084) | A, B | VERIFIED |  |
| Sec 5.3 (l.1109), Lemma 5.8 (l.1131) | A, B | VERIFIED |  |
| Sec 5.3, Lemma 5.9 (l.1152) | A, B | VERIFIED |  |
| Sec 5.4 (l.1182–1243) 组装 | A, B | VERIFIED |  |
| Lemma 5.10 的证明，后处理 (l.1279–1293) | A, B | VERIFIED |  |
| Sec 5.4 l.1206–1243; Lemma 5.10 的证明 l.1265–1300(共享核心) | A(论文的规则)；传入其他规则时为 B | VERIFIED |  |
| Sec 5.4, Algorithm 4 l.2–5 (l.1244, Sec 2 l.286–290) 基本情形 | A, B | GREEN | 未满足 |
| Sec 5.4, Algorithm 4 l.2 与 l.6–12 + Lemma 5.10 (l.1265) | A, B | VERIFIED |  |
| Sec 5.4 l.1206–1221, Mode B (D-8) | B | VERIFIED |  |
| Sec 5.4, Mode B (D-11): 精确高度的组装 | B | VERIFIED |  |
| Alg 4 l.2–12, Mode B 入口 | B | GREEN | 未满足：没有性质测试调用该入口 |
| Sec 5.5, Definition 5.11 (l.1303) | A, B | GREEN | 仅输入校验 |
| Sec 5.5, Definition 5.12 (l.1308) | A, B | GREEN | 仅输入校验 |
| Sec 5.5, Lemma 5.13 (l.1320) | A, B | VERIFIED |  |
| Sec 5.5, Lemma 5.14 (l.1342) | A, B | VERIFIED |  |
| Sec 5.5, Lemma 5.15 (l.1355) | A, B | VERIFIED |  |

#### Sec 6 枢轴路径证书

测试：单元、性质(Las Vegas)、差分。审查：`reviews/P4-REVIEW-owner-model.md`。

| 论文条目 | Mode | Status | GREEN 的原因或任务 |
|---|---|---|---|
| Sec 6, Definition 6.1 (l.1368) | A, B | VERIFIED |  |
| Sec 6.1 (l.1382–1392) 预处理与中位数收窄 | A, B | GREEN | 未满足 |
| Sec 6.1, Algorithm 5 (l.1394) NameRoutes | A, B | VERIFIED |  |
| Sec 6.1 Algorithm 5, Sec 6.2 l.1491, Lemma 6.8: Mode B 入口 | B | VERIFIED |  |
| Sec 6.1, Lemma 6.2 (l.1424) | A | GREEN | 未满足 |
| Sec 6.1, Lemma 6.3 (l.1439) | A | GREEN | 未满足 |
| Sec 6.2, Algorithm 6 (l.1454) Estimate | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.4 (l.1509) | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.5 (l.1530) | A, B | GREEN | 未满足 |
| Sec 6.2, Lemma 6.6 (l.1542) | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.7 (l.1560) | A, B | VERIFIED |  |
| Sec 6.3, Lemma 6.8 (l.1605) | A, B | GREEN | 未满足(期望 O(M+N) 时间未测量) |

#### Sec 7 到所属枢轴的辅助距离

测试：单元、性质、差分。审查：`reviews/P4-REVIEW-owner-model.md`(在溢出契约上 FAIL，见 2.2)。

| 论文条目 | Mode | Status | GREEN 的原因或任务 |
|---|---|---|---|
| Sec 7.1 (l.1642–1652) 边的分类 | A, B | VERIFIED |  |
| Sec 7.1, Lemma 7.1 (l.1653) | A, B | VERIFIED |  |
| Sec 7.2 (l.1662–1667), Lemma 7.2 (l.1668) | A, B | VERIFIED |  |
| Sec 7.3 (l.1692–1710) 片段、网格、日历、原子 | A, B | VERIFIED | D-20 的范围(审查 F-1，见 7.1) |
| Sec 7.3, Lemma 7.3 (l.1711) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.4 (l.1736) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.5 (l.1751) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.6 (l.1762) | A, B | VERIFIED |  |
| Sec 7.4 (l.1780–1841) 族、run、原子访问 | A, B | VERIFIED |  |
| Sec 7.4, Algorithm 7 (l.1843) OwnerDistances | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.7 (l.1871) | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.8 (l.1919) | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.9 (l.1944) | A, B | VERIFIED |  |

#### Sec 8 外层层次结构与单源算法

测试：单元、性质、差分、集成、回归。审查：`reviews/P4-REVIEW-outer.md`(公共入口和基本情形路径 PASS；外层流水线不在其范围内)。

| 论文条目 | Mode | Status | GREEN 的原因或任务 |
|---|---|---|---|
| Sec 8.1 (l.1966–2001) 外层状态图 | A, B | VERIFIED | D-32(P3-OUTER-DELETE-DOUBLE) |
| Sec 8.1, Lemma 8.1 (l.2002) | A, B | VERIFIED |  |
| Sec 8.1, Lemma 8.2 (l.2027) | A, B | VERIFIED |  |
| Sec 8.1, Lemma 8.3 (l.2053) | A, B | VERIFIED |  |
| Sec 8.2 (l.2076–2104) 数值尺度与原子替换 | A | GREEN | 未对齐的输入未做端到端检查(Q-79，Open)。任务：P4-SC14-UNALIGNED |
| Sec 8.2, Lemma 8.4 (l.2105) | A | GREEN | 同 Sec 8.2 行。任务：P4-SC14-UNALIGNED |
| Sec 8.3, Algorithm 8 l.2 零长度边的收缩 | A, B | GREEN | 未满足(单元和差分测试) |
| Sec 8.3, Lemma 8.5 (l.2145) | A, B | GREEN | 未满足(单元和差分测试) |
| Sec 8.3, Algorithm 8 l.4–7 基本情形 (Sec 2 l.286–288, Lemma 3.2) | A | VERIFIED |  |
| Sec 8.3, Algorithm 8 l.4–7 基本情形，二叉堆版 | A (D-1) | DEVIATES | 偏差 D-1(ADR 0008)：用二叉堆代替扫描 |
| Sec 8.3, Algorithm 8 l.8–17 外层构造 | A 仅在直接调用时(N < 2^64 时从 `paper_sssp` 不可到达，Q-04)；B 通过 `PaperParams` 强制 | GREEN | 已知缺陷：D-20 因日历的辅助量抛出异常(Q-85)。任务：P3-CALENDAR-SCALE-OVERFLOW |
| Sec 8.3, Algorithm 8 l.2–7 (l.2167) ShortestPaths 入口 | A | VERIFIED (base branch only) |  |

## 3. 与论文的偏差

包含说明、状态和相关问题的完整列表见 `docs/PAPER_MAPPING.md` 第 3 节。约束后续工作的决定是
`docs/adr/` 中的 ADR；目前唯一关于结构性偏差的 ADR 是
[ADR 0008](../adr/0008-mode-a-outer-base-case-variants.zh-CN.md)(D-1)。相关：
[ADR 0003](../adr/0003-three-implementation-modes.zh-CN.md)(模式)、[ADR 0007](../adr/0007-no-fast-math.zh-CN.md)。

| ID | 摘要 | 状态 | 适用于 |
|---|---|---|---|
| D-1 | Alg 8 l.5 的基本情形用二叉堆 Dijkstra(`paper-faithful-d1`)代替扫描版 | 已采用(ADR 0008) | A |
| D-2 | 用 `std::bit_width` 代替论文的对数表 | 候选(需要 ADR)；未使用 | A, B |
| D-3 – D-6 | 更简单的结构(线段树 split–findmin、binary lifting 的 LCA/LA、巡回起点的二分查找、以二叉/4 叉堆代替 Fibonacci 堆) | 候选；论文路径上都未使用 | A, B |
| D-7 – D-11, D-17 | Mode B 参数：阈值和分隔规模、Sec 5.4 的常数、H、NameRoutes 的重试上限和系数、精确高度的组装 | Mode B(D-8 和 D-11 已实现；D-10 需要协商) | B |
| D-12 | 把 −0.0 规范化为 +0.0 | 候选(在 `Len::finite` 中生效) | A, B |
| D-13 | 实数的多项式倍数用饱和运算代替溢出 | 已采用(Q-38) | A, B |
| D-14, D-16 | 仅用于测试的开关(关闭补充报价；显式块大小) | 仅测试 | 测试 |
| D-15, D-19, D-22 | 把和的有符号对实体化为一个实数 | D-15、D-19 为候选；D-22 已采用 | A, B |
| D-18 | 用整数除法求块索引 | 已在 P3-WORD-OPS 中解决 | A, B |
| D-20, D-21 | uint64 日历的范围条件；Alg 7 以 2^7 倍的单位运行 | 已采用(D-20 与溢出规则冲突，Q-85) | A, B |
| D-23 – D-27 | 饱和、128 位精确的森林长度、Sec 4 中 double 的拒绝规则 | 候选 | A, B |
| D-28 – D-30 | 在 Sec 5.1 中的同类做法(128 位根距离、饱和的 R_v、double 删除判定) | D-30 已采用；D-28、D-29 为候选 | A, B |
| D-31 | 通过对片段表的二分查找确定块 MST 边的类别 | 候选 | A, B |
| D-32 | Sec 8.1 的删除判定(l.1967)：右侧为无穷大时保留该边，w = +inf 时也一样 | 已采用(2026-11-30) | A, B |
| D-33 | [补充] `normalize` 检查弧长和链接长度(有限、非负、链接 ≤ c0·h)，违反时抛出 `std::invalid_argument` | 已采用(2026-11-30) | A, B |
| D-34 | 对 double，c0·h 按二进制展开计算，会有舍入；c0 = 2^k 或 3·2^k 时精确，目前所有调用方都有 c0 ≤ 2 | 已采用(2026-11-30) | A, B |

"候选"表示已记录在 `PAPER_MAPPING.md` 中、但尚未通过 ADR 接受。生效的偏差列在那里组件表的
Deviations 列中。

## 4. 正确性的检查方法

规则：`CLAUDE.md`(正确性规则、TDD)、`.claude/skills/correctness-review/SKILL.md`。

- **差分测试**(`tests/differential/`)。每个 SSSP 实现都与独立的 oracle(Bellman–Ford、小型层次结构用
  Floyd–Warshall、精确参考)比较。整数权重：完全相等。`double`：使用有文档的容差
  (`Tolerance::for_path_hops`，`docs/design/numerics.md`)；从未为了通过而放宽容差。外层构造在
  Mode B 中与 Bellman–Ford 和基线 Dijkstra 比较
  (`tests/differential/paper_experimental/test_outer_forced_vs_dijkstra.cpp`，PL-4–PL-11)。
- **`verify_sssp`**(`include/sssp/verify.hpp`、`src/verify/verify.cpp`)。最短路径树验证：
  `dist[s] = 0`；每条弧满足 `dist[v] <= dist[u] + w`；每条树弧都取等号；沿父节点能到达 `s`；不可达
  顶点为无穷大。它也用于每次基准测试试验(`docs/design/benchmark_protocol.md` 第 5 节)。
- **性质测试**(`tests/property/`)。用于组件：引理陈述的不变式(例如 Evaluate 的 I1–I8，现在在
  P4-PROPERTY-EVAL 中也有固定种子、带收缩的测试；Lemma 4.7 的上界；Estimate 的 Las Vegas 行为；
  日历的性质；Lemma 8.1–8.3，P4-PROPERTY-OUTER 加入了 Lemma 8.1 摆幅和小输入上
  Lemma 8.3 的穷举检查)。工作量上界在开启 diagnostics 时计数；这里不测量运行时间。
- **回归测试**(`tests/regression/`)。每个最小化的反例都在修复之前加入，并在 `tests/regression/cases/`
  中留有记录(例如 `20261127-outer-delete-double`、`20261127-normalize-invalid-lengths`、
  `20261127-evaluate-range-copies`)。
- **Sanitizer。** `make sanitizer`(preset `sanitizer`)和 GitHub Actions 的 `sanitizer` workflow。
  P4-SANITIZER：`main` b9a3f76 上的 sanitizer 45979821739 在全部测试(包括 Mode B 强制外层的测试)
  上成功。`main` 8133b84(包含 09d7e58、2d65d96 和 d0bd0cf)上 ci 46333107912 和
  sanitizer 46333107955 通过。7214201：push 的 ci 46338916012 成功；其 sanitizer 证据为
  分支运行 46333261653(push 的 sanitizer 运行被之后的 push 取消)。6a54f66(包含 e031252)的 push 的 CI
  仍在运行。
- **独立审查。** 由未编写代码的正确性审查者完成的四份审查(`docs/reviews/`，结论见 2.2)。尚未独立
  审查的内容：外层流水线(Alg 8 l.8–17)、Sec 8.2 的组装，以及完整的 Mode B 差分检查(P4-REVIEW 和
  P4-DIFF-MODE-B 为 TODO)。审查的 fuzz 次数见各报告，此处不再重复。
- **溢出契约**(`include/sssp/paper.hpp`；uint64 权重)。结果要么精确，要么调用抛出异常；从不返回错误值。
  - **Q-81**(已决定)：在 Estimate 的样本搜索中，路径长度 d + w 达到 2^64 时抛出
    `std::overflow_error`；这是实际路径的长度，契约允许。已在 P3-ESTIMATE-RADIUS-DOUBLE 中由测试固定。
  - **Q-83、Q-84**(已决定)：契约中的 d[u] + w 是到该顶点本身的暂定路径长度。状态副本的受约束距离
    是辅助量；只有当某顶点的所有副本都没有值时才抛出 `overflow_error`。已在 P3-EVAL-RANGE-COPIES
    中实现，并在 e031252 合并到 `main`(回归用例 `20261127-evaluate-range-copies`)。
  - **Q-85**(已决定)：D-20 的日历量是辅助量，不得抛出异常。实现(P3-CALENDAR-SCALE-OVERFLOW)尚不在
    `main` 上。
- **不使用 fast-math。** `cmake/Warnings.cmake` 强制 `-fno-fast-math`(ADR 0007)。

## 5. fallback 的处理

规则(`CLAUDE.md`)：只要 Mode A 或 B 用直接搜索而不是论文的构造处理某个区域，就推入一条
`FallbackRecord{reason, vertices, edges}`。静默的 fallback 是缺陷。

- **Mode A，外层。** 外层阈值 N > L_N^64(Sec 2 l.286，Alg 8 l.4)首次成立于 N = 589^64 + 1，
  对所有 N < 2^64 都不成立。因此每次 `paper_sssp` 调用都进入基本情形(Alg 8 l.4–7)，并以收缩后的
  规模 (N, m') 恰好记录一条 `FallbackRecord`：`paper-faithful` 为
  `outer: N <= L_N^64 (paper base case, scan Dijkstra)`，`paper-faithful-d1` 为
  `outer: N <= L_N^64 (paper base case, binary-heap Dijkstra, deviation D-1)`。这是论文自己的基本情形，
  是合法的；但 **在 `paper-faithful` 上测得的时间是零长度边收缩、基本情形 Dijkstra 和恢复的时间，
  而不是论文外层构造的时间。** 外层构造以论文常数接入(Q-04)，在这些规模下不可到达。
- **Mode A，局部。** 局部阈值 k > 2·L_k^4(Alg 4 l.2)首次成立于 k = 209,953。更小的实例进入局部
  基本情形，并记录 `local: k <= 2*L_k^4 (paper base case)`。在 Mode A 中，由于外层构造永远不会到达，
  这只在直接调用局部组件时发生。
- **Mode B。** 外层分支只记录其组件记录的内容：每个原子的 Alg 4 基本情形，以及达到重试上限时
  NameRoutes 的 D-10 记录。参数的选择不是 fallback；它以 `params.*` 计数器记录(`SSSP_DIAGNOSTICS=0`
  时也记录)。不支持的参数组合抛出 `std::invalid_argument`，构造中的异常直接传给调用方；不用其他
  搜索替代。单枢轴运行(t = 1)是论文的构造，不是 fallback(Q-72)。
- **Mode C。** `practical-local` 在收缩后源点分量只有一个顶点时，以及收缩后顶点数不超过
  `direct_search_max_vertices`(默认 16)时记录 fallback。
- **比例的报告方式(Q-69)。** 按原因分别给出 (`vertices` 之和) / N 和 (`edges` 之和) / m，并列显示，
  不跨原因求和(一个顶点可能属于多个原子)。代表值是局部基本情形(Alg 4)原因的比例。**时间总是与
  fallback 比例一起报告，放在相邻的列中。**
- **分母尚未决定(Q-82，Open)。** 记录保存的是收缩后的 (N, m')，但 `scripts/analyze_results.py` 用原始的
  n 和 m 去除；因此零长度边或不可达部分很多的输入，尽管没有任何部分运行外层构造，比例也会远小于 1。
  修复是 P6-FALLBACK-SHARE-DENOM(TODO)。在此之前，表中同时给出收缩后和原始的规模，不在不同输入
  之间比较比例。

## 6. 测量

### 6.1 方法

完整流程见 `docs/design/benchmark_protocol.md`(模式定义见 `docs/design/benchmark_schema.md`，runner 见
`docs/design/benchmark_runner_cli.md`)。摘要：

- 只用 `release` preset(`SSSP_DIAGNOSTICS=OFF`)；计数器来自单独的 `release-diag` 运行，绝不与时间混合。
- 每个算法使用相同的 `CsrGraph`、相同的源点(由种子选出)、相同的预热和重复次数；作业顺序用固定种子
  打乱；每个作业一个进程(为了峰值 RSS)。
- 时间分为 preprocess / sssp / tree / end-to-end；不包括图的生成和 I/O。
- 预热：1(标准)、2(full)。重复：开发时 5 次，发布的数字 20 次以上。
- 每次试验都要验证(`verify_sssp`)；验证失败记为失败，不丢弃。
- 统计量：中位数、平均值、p95、标准差和 n。
- 机器条件(交流电源、温度检查、前后负载记录)和环境元数据保存在结果旁边：见协议第 7 节和
  `benchmark` skill。
- 本报告的数字不使用 GitHub 托管的 runner。
- `main` 上 runner 中注册的算法：`dijkstra-binary`、`dijkstra-4ary`、`dijkstra-fibonacci`、
  `dijkstra-radix`(仅 uint64)、`bellman-ford`(oracle)、`paper-faithful`、`paper-faithful-d1`、
  `practical-local`(仅 uint64)。`paper-experimental`(Mode B)、`paper` 和 `paper-optimized` 是保留名，
  未注册，因此外层构造目前还不能通过基准测试 runner 运行。

### 6.2 结果(仅框架)

环境(机器、OS、编译器、git SHA、运行 id)：`not measured`。

时间单位为纳秒，n 次试验的中位数 [p95]。标为 `not measured`(未测量)的单元格等待任务
P6-BENCH-STANDARD(拟合等待 P6-SCALING)。`not applicable` 表示不适用。

| 图类型 / 权重 | n | m | 算法 | 试验次数 | 中位数 | 平均值 | p95 | 标准差 | fallback 比例，收缩后 (N/m') | fallback 比例，原始 (N/n, m'/m) |
|---|---|---|---|---|---|---|---|---|---|---|
| not measured | not measured | not measured | `dijkstra-binary` | not measured | not measured | not measured | not measured | not measured | not applicable | not applicable |
| not measured | not measured | not measured | `paper-faithful` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `paper-faithful-d1` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `paper-experimental` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `practical-local` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |

在该名称注册到 runner 之前，`paper-experimental` 行保持 `not measured`。

峰值 RSS：`not measured`。

规模拟合(任务 P6-SCALING，工具 `scripts/scaling_fit.py`，`make scaling`)：至少 4 个规模、跨越至少
2 个数量级；拟合的指数以及操作次数与 m + n log log log n 的比较：`not measured`。在 `paper-faithful`
上的拟合描述的是基本情形(扫描版或堆版 Dijkstra)，而不是论文的界；任何这样的结果旁边都必须说明这一点。

相对 `dijkstra-binary` 的加速比：`not measured`。

本草稿不对论文算法的速度作任何陈述。

## 7. 已知限制与未解决的问题

### 7.1 限制

`main` 当前的事实：

- 声称的 O(m + n log log log n) **没有复现**，也没有测量。在论文的常数下，外层构造在可行的输入上
  从不运行；它只在 Mode B 中运行，而在那里 D-7 降低了阈值，线性的主张不再成立。
- 使行保持 GREEN 的已知缺陷列在 2.3 中。已知的错误值只出现在 Sec 4 的 `double` 上(F-1、反例 2)；
  uint64 的缺陷是有效输入上的异常(F-4、D-20)。
- uint64 范围：Sec 7.3 的日历以 2^10·max R < 2^64 为充分条件(D-20)；更大的输入即使距离能表示，
  也可能抛出 `std::overflow_error`(Q-85；P3-CALENDAR-SCALE-OVERFLOW 和 P3-WIDE-SCALED-KEYS 不在
  `main` 上)。
- double 范围：只对整数和二进有理数(dyadic)权重确立了正确性(Q-55 方案 A、Q-63)。非 dyadic 的
  double 大多被外层构造拒绝(Q-87：实现者的报告，140 次运行中有 78 次被 Lemma 8.5 的等式检查拒绝)。
- Sec 8.2 的未对齐块没有端到端运行(Q-79；P4-SC14-UNALIGNED)。
- Mode B：外层分支不支持 D-8、D-11 和 D-9(Q-88)；完整的 Mode B 差分检查(P4-DIFF-MODE-B)和覆盖率
  报告(P4-COVERAGE)为 TODO。
- `practical-local` 只为 uint64 注册。

### 7.2 未解决的问题

来自 `main` 上的 `docs/research/open-questions.md`。

| ID | 内容 | 状态 |
|---|---|---|
| Q-79 | Sec 8.2 的未对齐块无法端到端运行(uint64 和 double 都受阻) | Open(P4-SC14-UNALIGNED) |
| Q-81 | Estimate 样本搜索：d + w 达到 2^64 时抛出异常 | 已决定：允许(路径长度) |
| Q-82 | fallback 比例的分母 | Open(P6-FALLBACK-SHARE-DENOM) |
| Q-83 | 溢出规则中的 d[u] + w 是否包括状态副本的受约束距离 | 已决定：不包括(已在 P3-EVAL-RANGE-COPIES 中实现，e031252) |
| Q-84 | 取副本最小值时没有值的顶点如何处理 | 已决定 |
| Q-85 | D-20 的日历量是路径长度还是辅助量 | 已决定：辅助量，不得抛出异常(实现不在 `main` 上) |
| Q-86 | 数值原因导致的 Lemma 7.9 违反应为 `std::logic_error` 还是 `std::domain_error` | Open |
| Q-87 | 是否在文档中写明 Mode B 的 double 范围 | Open |
| Q-88 | Mode B 对 NameRoutes 固定 t = 1，因此外层分支不能使用 D-9 | Open |
| Q-89 | Sec 8.1 没有库侧的检查器 `check_outer_states` | Open |
| Q-90 | 是否为接受的 c0 设上限(c0 = 2^30 时 Evaluate 不返回) | Open |
| Q-91 | `evaluate_normalized` 和 `PortionedEvaluator` 不检查手工构造的 `NormalizedHierarchy` | Open |
| Q-92 | 原子规模与外层 b。可由论文推出：每个原子的顶点数少于 b(Sec 7.3 l.1708、Lemma 7.5)，而 Alg 4 的 radial 分支需要 N ≥ 32(Sec 5.4 l.1206)，因此 radial 原子需要外层 b ≥ 33。b ≥ 64 时 radial 原子出现的次数无法由论文预测。来源：P5-EXP-THRESHOLDS(降低了阈值的 Mode B；`main` 7214201)中的观察 | Open |
| Q-05 | 整数对数表还是 `bit_width`(D-2) | 需要协商 |
| Q-43 | Estimate 中的多字整数 H 和 j | 需要协商 |
| Q-45 | Mode B 中 NameRoutes 的上限(D-10) | 需要协商 |
| Q-50 | 规范化后收缩节点的高度 | 需要协商 |

### 7.3 未合并的工作(不是结果)

下列任务在 `wip/*` 分支上有不在 `main` 上的工作(`docs/PROGRESS.md` 的 "Resume here")。它们都不是
本报告的结果；这里只列出状态。

| 任务 | 分支 | 状态 |
|---|---|---|
| P3-EVAL-ORIGIN-SATURATION | `wip/p3-eval-origin-saturation` | 修复已提交；证据到 GREEN 为止(缺少 REFACTOR 和 done)；已触发 CI |
| P3-CALENDAR-SCALE-OVERFLOW | `wip/p3-calendar-scale-overflow` | 修复和测试以 WIP 提交；证据中有 RED 事件，没有 GREEN；已触发 CI |
| P3-EVAL-DOUBLE-ROUNDING | `wip/handoff`(仅草稿) | 尚未开始(TODO) |
| P4-COVERAGE | `wip/coverage-main` | 已提交覆盖率 workflow(仅手动触发)；没有 TDD 证据(TODO) |

## 8. 复现步骤

前提：C++20 编译器、CMake、Ninja、`uv`。论文在本地获取(不提交)。

```sh
make bootstrap                 # toolchain / dependencies check
make fetch-paper               # paper text into .cache/paper/ (git-ignored)

# build and test (preset ci: -Werror)
make PRESET=ci build
ctest --preset ci
make test-differential PRESET=ci
make test-property PRESET=ci
make test-regression PRESET=ci
make sanitizer                 # ASan/UBSan preset

# full local gate
make verify

# benchmarks (release preset, idle machine; see the protocol)
cmake --preset release && cmake --build --preset release -j
make benchmark-smoke           # quick sanity
make benchmark                 # standard suite
make benchmark-full            # large graphs
make report                    # aggregation and figures
make scaling                   # scaling fit
```

基准测试运行只有在 `docs/design/benchmark_protocol.md` 第 7 节的条件下(机器空闲、交流电源、无温度
限制)才有效。运行 id 和所测构建的提交 SHA 随结果一起保存。
