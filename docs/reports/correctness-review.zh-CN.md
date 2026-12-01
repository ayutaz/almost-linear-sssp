# 修复后的正确性证据

[English](correctness-review.md) | [日本語](correctness-review.ja.md) | **简体中文**

状态：进行中，2026-12-02。本文对照历史独立审查、后续回归测试、独立参考算法和负责人源码
审计。后续修复尚无另一人重新审查的记录。历史结论仍对应原始源码快照。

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
| Sec 7/8 宽键 | 物理距离可表示时 scaled R/U+ 和径向坐标仍可超出64位 | 42383f2 在46707103402通过12项，a4fed1e强化旧范围测试 | 完整门控待完成 |
| Mode B | Q-03四设置、全部10类、20 seeds、两权重类型和局部簇 | ddb6b3e，ci 46691984229 / sanitizer 46691992397，距离/父节点/分支缺陷检出3/3 | 验证任务 DONE |
| Sec 8.2 SC-14 | 至少300个实际 unaligned 输入的精确距离和树 | f7a91f7 / 46707293822，395候选、300符合、1185次BF/树检查，缺陷检出2/2 | 完整 ci 46708286668 / sanitizer 46708293153 通过，合并 c0f9abf |
| 覆盖率 | src/paper去重后可执行行至少90%，解释遗漏 | 7002050准备严格LCOV计数，最终源码尚未实测 | 未测量 |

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

## 剩余闭环与限制

宽键完整CI/sanitizer、合并源码验证和最终至少90%的覆盖率报告仍必需。D-35向外舍入gap
可能增加求值工作。D-36是数值表示偏差；有效AuxGraph边界的验证并未建立所有上游
projected routing表示范围。现有double拒绝条件和开放问题仍明确列为限制。有限差分样本和
操作计数不证明论文的期望时间定理。可行规模的Mode A公开调用使用有记录的外层基本情形，
强制构造的证据属于Mode B。

历史报告：[hierarchy](../reviews/P4-REVIEW-hierarchy.md)、
[local](../reviews/P4-REVIEW-local.md)、[owner/model](../reviews/P4-REVIEW-owner-model.md)、
[outer](../reviews/P4-REVIEW-outer.md)。详细观察和原始判定保留，当前任务及精确验证源码见
[TASKS](../TASKS.md)、[PROGRESS](../PROGRESS.md)。
