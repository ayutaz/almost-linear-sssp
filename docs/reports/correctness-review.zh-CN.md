# 修复后的正确性证据

[English](correctness-review.md) | [日本語](correctness-review.ja.md) | **简体中文**

## P8后续调查（2026-12-03）

P8修复及有限范围的模型与输入契约验证见[限定结果报告](p8-results.zh-CN.md)。预注册主实验及最终CI/sanitizer均已在GitHub Actions上成功：主实验480个进程全部完成，失败与缺失均为0。已接受的pilot及百万顶点失败4例单独保留。一般实数正确性、终止性及完整期望工作量账本仍未解决，尚未确立论文完整复现。 既有95.15%行覆盖率属于原快照，P8没有重新测量覆盖率。

状态：范围限定的独立智能体 PASS，2026-12-02。本文对照历史独立审查、后续回归测试、独立参考算法和
负责人源码审计。历史结论仍对应原始源码快照。

P4-REVIEW-OUTER-B 对完整 Sec 8.2/8.3 Algorithm 8 路径、`uint64_t`/`double` 交叉的四个 Q-03 模式 B
设置以及有限 D-35/D-36 fixture 给出范围限定的 PASS。
独立智能体最终测试的固定源码为 `eb0ae581dd6dc2228fa3c6c03cdbb53f39f4a9e0`：
[专用测试及变异检查](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46779867270)、
[ci](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46779866161) 和
[sanitizer](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46779870205) 标识此次尝试。
专用运行成功，原源码GREEN和恢复后REFACTOR均通过全部11项；ci 的8个作业和 sanitizer 的4个作业均在同一完整测试头上成功。四个变异均成功编译、
以真实Catch2 assertion失败检出并恢复原hash：丢弃距离、缺失父边、D-35普通减法和
D-36反转删除谓词。修正后的D-35 certificate-only F-star没有state arc，独立要求有限的
兄弟gap是精确步行长度2^53+1的上界。历史失败保留：e050c94检出2/4，bbaed7d和
b71d5df检出3/4，最后未检出项为D-35。详情见[范围限定的审查报告](../reviews/P4-REVIEW-outer-mode-b-20261202.md)。
这是独立 AGENT 评审，不是人工评审或全输入证明。
首次专用运行通过8项；两个scaled设置的输入在调用solver前不满足适用条件。
修正后的输入规模为1020，此时L_N=10且1020>10^3。严格分支断言保留，这不是solver反例。

原典为 arXiv:2611.34911v1，Sec 2–8，缓存 PDF 的固定 SHA256 为
`0dc54949de1f27014e25609c44146a2718142f2a97205992423e78e692d609bc`。
PDF 和全文文本是本地研究输入，不在此重新分发。

| 范围 | 发现或验收检查 | 当前证据 | 状态 |
|---|---|---|---|
| Sec 4 原点规则 | 饱和到期值和槽终点使整数比较失效 (hierarchy F-4) | 382fe33，验证 cb795f8，ci 46668717385 / sanitizer 46668724620 | 修复已验证 |
| Sec 4 double gap | 消去误差可能产生不可实现的补充报价 (hierarchy F-1、local F-2) | D-35 / ADR 0009，46f8f18 以 a9560bd 验证，26项目标检查，ci 46681686728 / sanitizer 46681696574 | 在记录检查范围内验证 |
| Sec 4 无效输入 | 接受无效根弧和非有限链接，或无法终止 (hierarchy F-2/F-3) | P3-NORMALIZE-INVALID，8133b84，当前基础7002050通过 ci 46704429788 / sanitizer 46704437143 | 回归检查已验证 |
| Sec 5 / 副本距离 | 超出范围的受限副本导致可表示的顶点距离也被拒绝 (local F-1) | Q-83 / P3-EVAL-RANGE-COPIES，当前基础7002050完整门控通过 | 记录的顶点/副本规则已验证 |
| Sec 7 辅助运算 | 不可松弛的缩放边触发溢出 (owner-model F-1) | b80166f，验证 e2f2f61，ci 46669499057 / sanitizer 46669507887 | 先前修复已验证 |
| Sec 7/8 宽键 | 物理距离可表示时 scaled R/U+ 与径向坐标仍可超出64位 | d328081: 46718600103 的两个55项阶段、ci 46718598483 / sanitizer 46718603875 通过，合入747e769 | 在有效 AuxGraph 边界验证修复 |
| Mode B | Q-03四设置、全部10类、20 seeds、两权重类型和局部簇 | ddb6b3e，ci 46691984229 / sanitizer 46691992397，距离/父节点/分支缺陷检出3/3 | 验证任务 DONE |
| Sec 8.2 SC-14 | 至少300个实际 unaligned 输入的精确距离和树 | f7a91f7 / 46707293822，395候选、300符合、1185次BF/树检查，缺陷检出2/2 | 完整 ci 46708286668 / sanitizer 46708293153 通过，合并 c0f9abf |
| 覆盖率 | src/paper去重后可执行行至少90%，解释遗漏 | 68277c2 / 46743115824: 1650项CTest，10268/10791 = 95.15%，完整映射 | 已接受，523未命中行保留在分母 |

## 合并源码验证

冻结合并C++源码2c44d5d通过 ci 46726448088 / sanitizer 46726454516。
真实工具修复2cf8ceb保留相同src/include/tools/build输入，并通过 ci 46733989041 /
sanitizer 46733996187。实际Debug Python为988通过/2项条件跳过，Release互操作为104通过/
无跳过。这些是不同构建模式的检查，不是新增基准样本。

之前coverage 46726451195通过全部1650项CTest但核算失败。
修正后68277c2 / 46743115824通过全套测试、规范化及完整映射的90%门禁。
接受结果与保留的遗漏如下。

Q-79记录有限uint64 SC-14/PL-11闭环，Q-82记录已实现的原始/收缩后逐原因fallback策略。
Q-87明确double范围与拒绝输入，更广实权outer支持仍开放。其他限制包括Q-05/43（word
model）、Q-45（小P接受率）、Q-50（收缩后高度）、Q-86（数值异常类型）、Q-88（outer
t=1）、Q-89（测试侧checker）、Q-90（调用方大c0）、Q-91（修改后的规范化输入）、Q-92
（大atom的必要条件不保证出现）。见当前[问题台账](../research/open-questions.zh-CN.md)。
CI通过不会自动解决这些问题。

## 已接受的唯一源码行覆盖率

源码68277c2 / [coverage 46743115824](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46743115824)
通过全部1650项CTest和严格90%门禁：**src/paper唯一可执行行10791中命中10268，95.15%**，
27个文件的523行未命中。同一二进制还导出零命中的完整映射集合；实测profile未包含的额外
src/paper行数为零。214项全局function hash警告仍保留在原始日志，不隐藏。这是源码行
覆盖率，不是分支或全部template instantiation覆盖率。4个固定hash的纯实例化CPP没有
可执行CPP行，其对应可执行头文件计入分母。零行文件为n/a，不是100%。

| 范围 | 行 | 命中 | 未命中 |
|---|---:|---:|---:|
| hierarchy | 2336 | 2193 | 143 |
| local | 1867 | 1803 | 64 |
| model | 272 | 272 | 0 |
| outer | 1517 | 1414 | 103 |
| owner | 1758 | 1617 | 141 |
| pivots | 868 | 827 | 41 |
| primitives | 2147 | 2116 | 31 |
| entry (`sssp.*`) | 26 | 26 | 0 |
| **总计** | **10791** | **10268** | **523** |

范围总数重组自保存的逐文件汇总。全部未命中行ID保留在
[实测汇总](../../results/summary/paper_line_coverage.json)，源码、workflow、artifact、规范化及
下载member的hash见[来源记录](../../results/summary/paper_line_coverage_provenance.json)。

- **hierarchy（143）:** 无效结构/link/offer/规范化检查、违规诊断、浮点原点拒绝、空/portion
  调度边界和move/emission accessor。并非将全部路径断言为不可达。
- **local（64）:** 不一致的atom替换/capping、规模/index/cycle限制、不兼容分解/坐标，以及
  assembly/quotient内部一致性保护。
- **outer（103）:** 错误辅助数据、scale checker的负例报告、数值helper边界，以及求值后顶点
  无有限值的拒绝。
- **owner（141）:** 错误分类/T'信息、calendar checker失败、scaled distance/family cell保护、
  直接wide-family overload，以及promotion中无效顺序/父节点/边/R/radius检查。
  end-to-end promotion覆盖不代表全部独立overload或无效输入分支均被执行。
- **pivots（41）:** parameter/range/table边界、内部证书一致性及错误参照数据的检查报告。
- **primitives（31）:** 规模/index/forest保护、Fibonacci heap在2^32次discard后的世代绕回、
  未观察到的root-list分支，以及query查询信息accessor。

全部遗漏行均保留在分母，覆盖它们需要额外的定向测试。**Mode A外层条件 N > L_N^64
对native N < 2^64不可达**，但共享构造行可通过Mode B或直接component调用命中。
95.15%或entry全部行命中均不证明公开Mode A调用执行了外层构造。

## 记录观测的范围

f7a91f7 / Actions 46707293822 的 full-mantissa double 属性使用不变的严格容差，完成
600次精确参考求值、13,096个顶点求值，最大相对误差4.39043e-16。基于跳数的容差未改。
这一有限样本检查层次求值，不涵盖完整外层算法的所有实权重输入。Mode B 的PL-10样本有
134次已验证返回与6次非二进有理权重拒绝。拒绝是该输入的失败，不计作成功返回或参考替代。

SC-14用精确P=1路径名隔离Sec 8.2。所有候选，包括无unaligned块的候选，都在三个源上与
独立编写的128位Bellman–Ford比较。恢复树检查`dist[source] = 0`、每条弧可行、父边tight及父链可达源。
395候选中300个符合条件，全部1185次距离/树检查通过。临时缺陷均实际编译，触发真实
assertion失败 (CTest 8)，且原源码哈希已恢复。这与NameRoutes随机搜索覆盖是独立证据。
Mode B矩阵的固定adversarial类别在改变solver RNG时重复拓扑，不是20个不同随机拓扑。

## 负责人对宽键边界的源码审计

d328081 的 uint64 包装层仅将辅助的输入单位距离视图缩回原类型，并向哨兵饱和。
缩放距离、日历、atom、family、注册、到达/发射记录、分支元数据和扫描次数保留宽值。
提升过程从 T' 的原父边重建 R，检查根、顺序、端点以及给定的有限或饱和 R，保留顶点/边标识。
T' 包含合并 pivot 后未切断的 MST 边，并非折叠成半径 spoke 的树。

顶点数少于 2^32、树边为 uint64 时，R < 2^96，scaled R < 2^103，
U+ < 2^104，而首个至少为 scaled R 四倍的格点小于 2^106。
其他辅助和保守饱和。整数外层删除判定先检查非负右项：任何一项达到 128w 就不删除。
剩余每项均小于 2^71，因此三项相加不会绕回 UInt128。物理弧保留 W，外层径向坐标使用
CalendarKey<W>。独立网格原点为原始边权，可表示为输入单位；后续倍增保留原饱和规则。

目标 Actions 46718600103 在两个阶段均验证 d328081 的55项。导入证据前核对了精确源码、
任务范围与既有事件前缀。随后完整 ci 46718598483 与 sanitizer 46718603875 通过，在747e769合入精确验证源码。
本审计不是新记录的另一位人员的独立评审。完成记录同步当前映射表和 API 注释。

## 剩余闭环与限制

合并源码门禁、最终至少90%的行覆盖率要求以及 P4-REVIEW-OUTER-B 同一源码的 ci/sanitizer 全门禁，
均已在上述范围内通过。独立 AGENT 的判定覆盖 Sec 8.2/8.3 完整 Algorithm 8 路径、`uint64_t`/`double`
的 Q-03 四设置和有限 D-35/D-36 fixture，并不证明全输入正确性。详情见[范围限定的审查报告](../reviews/P4-REVIEW-outer-mode-b-20261202.md)。D-35向外舍入gap
可能增加求值工作。D-36是数值表示偏差；有效AuxGraph边界的验证并未建立所有上游
projected routing表示范围。现有double拒绝条件和开放问题仍明确列为限制。有限差分样本和
操作计数不证明论文的期望时间定理。可行规模的Mode A公开调用使用有记录的外层基本情形，
强制构造的证据属于Mode B。

历史报告：[hierarchy](../reviews/P4-REVIEW-hierarchy.md)、
[local](../reviews/P4-REVIEW-local.md)、[owner/model](../reviews/P4-REVIEW-owner-model.md)、
[outer](../reviews/P4-REVIEW-outer.md)。详细观察和原始判定保留，当前任务及精确验证源码见
[TASKS](../TASKS.md)、[PROGRESS](../PROGRESS.md)。
