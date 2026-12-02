# ADR 0011：P8模型边界与层次输入契约

[English](0011-p8-model-and-input-contracts.md) | [日本語](0011-p8-model-and-input-contracts.ja.md) | **简体中文**

状态：契约已采纳，2026-12-02；执行验收另行记录。
相关：[P8判定标准](../reports/p8-claims.zh-CN.md)、ADR 0009/0010、Q-43/45/50/86/88–92。

添加独立的generic精确运算原型，不替换现有Len、图类型、整数/double API或SSSP管线。
有限backend提供copy/add/compare/equal；generic层处理独立infinity、逐次doubling和signed pair。
比较采用cross-add，不公开scalar差值、实数bit/log或地址操作。有界有理数测试backend及抽象
运算台账与bit费用分离。这不是任意实数实现，也不是完整复现结论。

Q-50采纳现有表示：收缩后高度为unit nu，原高度保留为metadata，连接常数为2c0。
重新附着的link满足length <= c0*h < 2c0*nu。此决定不修改源码，也不消除数值限制。

`evaluate_normalized`和`PortionedEvaluator`要求经`normalize`及`order_children`生成、由调用方
继续保持不变式的trusted IR。struct仍可修改，C++类型不保证不可变性；手工构造或修改后的IR
没有全面验证保证。`evaluate`构造IR，但H1/H3/H6及protected-target仍是输入/调用方义务，
它不是全部数学前提的验证器。

c0保持文档规定的固定连接常数。很大的有限c0可能产生不实用的slot数，这不等于数学非终止。
不添加任意小cap并称其为论文条件。若将c0视为调用方变量，须计入其费用；现有builder的小固定值不变。

protected-state及Sec 8.1 oracle保留在测试中，不向生产加入未计费的最短路计算或重复全面检查。
已检测数值domain拒绝与内部不变式错误分开，不将所有未输出`logic_error`改为`domain_error`以掩盖缺陷。

Q-43核对现有multi-word实现及台账。Q-88在外层adapter拒绝D-9时不是活动wrong-H运行缺陷。
将来启用D-9须在`projected.instance.t`确定后推导H。D-10重试上限与论文无上限的随机字论证分开；
本决定不启用新的外层变种。

原型、搜索修正和新增测试需要真实TDD及同源码CI/sanitizer。此ADR本身不声称新的CI成功。
Q-92的atom条件仅为必要条件，不保证radial分支出现。饱和、舍入、wide key、完整工作量和理想随机字
义务仍未解决。本ADR不取代0009/0010；未来修改本契约/调查选择需要新的ADR。
