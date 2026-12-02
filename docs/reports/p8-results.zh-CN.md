# P8 限定范围结果

[English](p8-results.md) | [日本語](p8-results.ja.md) | **简体中文**

状态：主cohort已在本限定分析中接受；定理/模型结论仍限于本范围，独立artifact review已scoped PASS（8 artifacts、1,299 members、18 raw-to-report bridges）。
测量源码checkpoint：364834b58876ebe9033d77dbc357ad01438fcaa5。
准确的binary provenance已随已接受的gate run另行记录。

本报告记录针对 arXiv:2611.34911v1 的有限调查。有限实现证据、论文抽象模型、
期望工作量主张和已测量cohort结果分别记录；不声称完整定理复现。

## 静态和语义结果

当前green-scope索引记录GREEN前缀状态的38行。各行的有限source/test范围和
剩余缺口保持不变。该索引是 results/summary/p8/green-scope-review.json（原始数据来自
results/summary/p8/mapping-audit.json 与
docs/PAPER_MAPPING.md 的静态核对，不证明每个caller都会调用该符号，也不证明论文的
全部边界。

语义契约审计记录如下：

- Q-50：normalize使用缩约后的高度nu和连接常数2*c0，并单独保存原始高度。这是
  表示契约；一般实数权重证明义务仍然独立存在。
- Q-86：算法性的missing emission与数值输入拒绝使用不同异常类型。有限fixture不
  证明所有caller都会产生emission。
- Q-89：outer-state检查保持test-only。有限property/differential检查不足以增加
  未计费的production验证。
- Q-90：大的有限c0可能不实用，但不等于数学上的不终止；不主张任意上限。
- Q-91：evaluate是执行normalize/order的安全入口，normalized/portioned入口是
  trusted normalized-IR API。安全入口也不会为所有外部hierarchy验证H1/H3/H6或
  protected-state caller假设。
- Q-92：radial构造保留atom-size和projected-routing前提。缺少更小fixture是coverage
  边界，不是定理反例。
- protected state是输入义务。独立tight-arc oracle和I1–I8检查覆盖命名fixture，
  但不会为所有外部hierarchy自动生成该义务。

## 数值和模型结果

D-13饱和在选定的support、grid、SCC和sentinel边界具有有限integer/dyadic
property证据。对于四舍五入double以及所有D-23/D-26/D-29 caller，饱和保留每个
后续决策的caller级证明仍未解决。

scalar materialization、向外舍入double、multiword、UInt128和restoration是已记录的
偏差或限定表示。ExactOps是带bounded exact-rational adapter的isolated有限register
prototype，不是任意实数实现，也不替换现有SSSP API。当前限定证据为ExactOps 8 tests、
Estimate 3 tests、separate-search 4 tests、core 12 tests以及built mutations 3/3。
target 46911208866在记录中是whole-workflow formatting failure，不是成功gate证据；这些仅是限定证据。

D-31有两个分开的义务。有限local-window测试在有界案例中把分类和counter与独立
参考实现比较。lookup bound在valid Calendar和caller invariant下是有条件的解析依据。
CI gate可以验证实现行为，但不能证明该解析前提；完整caller费用台账仍未解决。

Q-43的multiword H/j以及eta/t边界有有限边界证据。uniform randomness假设和期望
工作量传播依赖模型契约，边界测试本身不能确立它们。

## 限定范围C1–C9矩阵

| 主张 | 限定评估 | 保留的边界 |
|---|---|---|
| C1 | 未解决 | 有限trace和ExactOps不能完成抽象比较/加法模型及其完整工作量台账。 |
| C2 | 仅在已命名的有限整数范围内支持，并以已接受的同源码gate为前提 | 独立oracle、tree检查和边界测试不会扩展到所有实数输入。 |
| C3 | 未解决 | 没有覆盖论文实数权重模型全部输入的证明。 |
| C4 | 仅在命名的有限IEEE-754域内支持 | IEEE-754全域行为仍未解决；non-dyadic拒绝是输入失败，舍入结果不是精确实数距离。 |
| C5 | 仅在命名的有限Mode B范围内支持 | Mode B全域正确性仍未解决；改变的阈值和重试规则不是faithful Mode A执行。 |
| C6 | 未解决 | 有限seed、确定性PRNG轨迹和重试上限不能证明几乎必然终止或期望工作量。 |
| C7 | 未解决 | validation、storage、数值工作、D-13 caller影响和D-31费用仍不在完整论文边界证明内。 |
| C8 | 由已接受的同VM main cohort条件支持 | 不是专用machine性能认证或定理证明；独立artifact review已scoped PASS（8 artifacts、1,299 members、18 raw-to-report bridges）。 |
| C9 | 按native执行计划未解决 | native顶点规模不能满足原始外层阈值；直接组件和Mode B不能关闭C9。 |

## 实验结果

已接受的main cohort为run 46928530795、attempt 1，measured source为
364834b58876ebe9033d77dbc357ad01438fcaa5，analysis/protocol source为
1b6a6cfc64f262144e51f2d9fb35ea5e9653ce47；code checkpoint为D (`84f29361d4a0ac9cb158412ce4f337f15ed9a0ae`)。6条curve共有480 planned/attempted/finished/complete，
failed/missing/partial/interrupted均为0。report包含1,200 raw和1,200 usable records：Release 960、
timed 720、warmup 240、diagnostic 240。预注册size为100、1,000、10,000、100,000，d=2/16，
graph seed 1/17/1000，order seed 20261202，process limit 180秒，virtual-address allocation limit
6,000 MiB。4个pilot allocation failure属于pilot，没有合并入main；main failure为0。

main publisher report为artifact 15632428130（21,449,990 bytes、24 members），run receipt中的archive
SHA-256为 `abbece06e2487bd549c0f9346d42ab9bee33f86b94cfd06aa46a9a3a8270aa4b`。6个curve inventory、raw records和
receipt metadata均保留；full analysis由695,272,525-byte member无损压缩为3,773,481 bytes。这是analysis-only，未重新测量solver。

每条完整curve位于同一VM，但不同curve可能使用不同托管VM。Mode B的solver seed
1/17/1000嵌套于各graph seed；确定性算法没有solver-seed轴。三个graph cluster提供的
不确定性仅为探索性，并与VM差异混杂，不能作为专用机器性能结论。

main `fits.json`包含预注册的`times_ns.sssp` power fit。每个Release行使用4个size、3个graph seed和12个fitted observations；Mode B使用108个raw trials，其余每个fit series使用36个raw trials。
95% interval是对3个graph-seed exponent做的探索性bootstrap；alpha是它们的平均值，不是pooled alpha fit。16个diagnostic行因diagnostic timing不是Release performance sample而全部refused。

| d | Release algorithm | alpha | 95% graph-seed CI | release-diag |
|---:|---|---:|---|---|
| 2 | dijkstra-4ary | 1.3263156281 | [1.0295350431, 1.6585431904] | refused |
| 2 | dijkstra-binary | 1.3766403467 | [1.0515710085, 1.6675153958] | refused |
| 2 | dijkstra-fibonacci | 1.3600268934 | [0.9517565260, 1.7720049529] | refused |
| 2 | dijkstra-radix | 1.2900289241 | [1.0098107720, 1.5494210067] | refused |
| 2 | paper-experimental | 1.2815248587 | [0.7773315276, 1.7220683345] | refused |
| 2 | paper-faithful | 1.7001857694 | [1.3484655059, 1.9915774939] | refused |
| 2 | paper-faithful-d1 | 1.1832474762 | [0.9068279693, 1.4205195144] | refused |
| 2 | practical-local | 1.3885145388 | [0.7697751551, 2.0066323556] | refused |
| 16 | dijkstra-4ary | 1.2727596598 | [1.1988670569, 1.3188200780] | refused |
| 16 | dijkstra-binary | 1.2252199466 | [1.1547042831, 1.2837766867] | refused |
| 16 | dijkstra-fibonacci | 1.2009934035 | [1.1878221746, 1.2108479472] | refused |
| 16 | dijkstra-radix | 1.2474813596 | [1.1955321896, 1.2786699969] | refused |
| 16 | paper-experimental | 1.2431096137 | [1.2244597931, 1.2612018718] | refused |
| 16 | paper-faithful | 1.7274062362 | [1.7205954947, 1.7310084226] | refused |
| 16 | paper-faithful-d1 | 1.1714634773 | [1.1088223573, 1.2089377816] | refused |
| 16 | practical-local | 1.1975749490 | [1.1648023181, 1.2146185933] | refused |

每个non-baseline timing行都必须与fallback volume一起读取。完整的逐原因fallback表见
[analysis.json.gz.part-0001](../../results/summary/p8/multiseed/main/analysis.json.gz.part-0001)；同一main cohort的timing/fallback totals和逐原因aggregate见[summaries.json](../../results/summary/p8/multiseed/main/summaries.json)。文件来源和哈希见
[data-manifest.json](../../results/summary/p8/multiseed/main/data-manifest.json)；baseline行不分配fallback share。
这些表支持accounting和censoring解释，不支持绝对性能排序或定理主张。

fallback来自对应的诊断build，并非Release计时中的埋点。与timing并读时须匹配密度、
graph/solver seed、size和source。逐原因count是发生次数，区域顶点/边之和不是去重的输入覆盖率；
按输入归一化的比值可能超过1，不能截断。完整恢复步骤见[归档说明](../../results/summary/p8/multiseed/README.zh-CN.md)。

已接受pilot统计仍为48 planned/attempted/finished、44 complete、4 failed，partial/missing/interrupted为0，
report结果仍是failure。analysis-only pilot replay为run 46926710245，analysis source为
`f48c7f95b49d9cdf54d0df66cf0d775969ae7b12`，verified ZIP artifact为15629244947（2,672,608 bytes、11 members）。
replay report包含114 raw和114 usable，其中4条是failure records；Mode B fit因缺少million-scale data而refused，G1 bootstrap也refused。

6,000 MiB是virtual-address allocation limit，不是peak RSS。peak RSS未测量；process receipt的timestamp/elapsed也未记录，因此不能解释为whole-process timing，
construction也没有独立计时。pilot的4个allocation failure按该limit记录，但尚未证明是physical-memory原因。

Gate provenance：binary/source A C++ [CI 46914953514](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914953514)
(Debug 1684、Release 1664)与[sanitizer 46914961405](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914961405)
(1676)成功。执行编排checkpoint C的[CI 46923403547](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46923403547)
成功（Python 1114 passed、2 skipped、Release interoperability 104 passed），
[source sanitizer 46923413930](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46923413930)也成功。
最终执行代码checkpoint D的[CI 46928189148](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46928189148)和
[sanitizer 46928191764](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46928191764)也成功（Debug 1684、Release 1664、Python 1127 passed/2 skipped、Release interoperability 104 passed、sanitizer 1676）。log SHA-256记录在[validation.json](../../results/summary/p8/validation.json)。

测量的C++/build/benchmark输入在A与D/E之间完全一致，D与E的执行代码也一致。
E增加注册文档、数据和Git属性。后续报告与集成提交不标记为另外运行CI验证的SHA。

## 源码边界

受理契约为 [p8-claims.zh-CN.md](p8-claims.zh-CN.md)。静态审计为
[P8-BOUNDS-AUDIT.md](../reviews/P8-BOUNDS-AUDIT.md)、
[P8-NUMERIC-MODEL.md](../reviews/P8-NUMERIC-MODEL.md)、
[P8-SEMANTIC-CONTRACTS.md](../reviews/P8-SEMANTIC-CONTRACTS.md)。main fit/provenance package保留在 `results/summary/p8/multiseed/main/`，完整fallback逐原因数据可从上述压缩分析链接恢复。
历史report正文保持不变；后续证据加入current prefix。
