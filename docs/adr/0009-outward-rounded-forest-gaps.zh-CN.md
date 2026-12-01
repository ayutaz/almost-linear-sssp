# ADR 0009：对 double 森林 gap 向外舍入

[English](0009-outward-rounded-forest-gaps.md) | [日本語](0009-outward-rounded-forest-gaps.ja.md) | **简体中文**

日期：2026-12-02。状态：接受设计，实施验证尚未完成。
任务：P3-EVAL-DOUBLE-ROUNDING。偏离：D-35。论文：Sec 4.2、Lemma 4.4–4.5、
Sec 4.3、Alg 2 l.6、Lemma 4.6。替代 D-27 对 gap 可向下舍入到小于所证明步行长度的许可。

大前缀之后，F 根距离之差可能丢失较小的连接长度。评审的权重为 2^53、2、3 的路径从源点 1 返回 4 而非 5。
843f729 的 CI 46670505823 确认了两个回归例和精确参考性质测试的 704 次断言失败。

保留现有最近舍入的根距离以兼容，只为 double 添加上下界数组。使用定向加法扩展区间。有限和由 TwoSum
恢复舍入残差；仅当残差指向所需边界之外时，才用 nextafter 移动一个可表示步长。正溢出的下界为 DBL_MAX，
上界为 infinity。沿用现有 double 契约的 IEEE 最近舍入与禁用 fast-math 前提，不改变浮点环境。

LCA 为 l 的森林移动 a–b 用朝 +infinity 舍入的 (hi[a]−lo[l])+(hi[b]−lo[l]) 计算。
每个差界定其精确根距离差，总和界定森林步行。累计遍历 charge 时也向 +infinity 舍入。因此 gap 不会因消去
而低于其证明的步行长度。无穷上界仍保守，并抑制补充 offer；受保护 witness 仍使用原始状态边。
能精确表示的运算仍精确，uint64 的运算和顺序不变。

新增数组使用 O(N) 空间，每个森林步骤使用常数次运算。计数器包含新增长度加法和残差比较。nextafter 属于
论文 opaque-real 模型之外的数值操作。增大的 gap 可能增加 evaluator 工作量，因此不对舍入输入声称论文的
精确实数运算工作量界。不得为通过修复而放宽最短路误差容限。

验收要求最小回归例、600 次 full-mantissa 精确参考运行、现有精确运算及范围测试，以及完整 ci/sanitizer。
本 ADR 本身不证明实现已通过验证，也不解决其他 double 拒绝条件(D-24、Q-87)。
