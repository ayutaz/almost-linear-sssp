# P8 限定範囲の結果

[English](p8-results.md) | **日本語** | [简体中文](p8-results.zh-CN.md)

状態：主cohortはこの限定分析について受理済み。定理・モデルの判定は限定されたままで、独立artifact reviewはscoped PASS（8 artifacts、1,299 members、18 raw-to-report bridges）で完了した。
計測対象のソースcheckpoint：364834b58876ebe9033d77dbc357ad01438fcaa5。
正確なbinary provenanceは受理済みgate runと別に記録する。

この報告は arXiv:2611.34911v1 に対する限定した調査を記録する。有限の実装根拠、
論文の抽象モデル、期待処理量の主張、測定済みcohortの結果を分離し、完全な定理再現を
主張しない。

## 静的・意味論の結果

現行のgreen-scope台帳はGREEN接頭辞ステータス38行を記録している。各行の有限な
source/test範囲と残る課題を保持している。これは
results/summary/p8/green-scope-review.json（元データは
results/summary/p8/mapping-audit.json と docs/PAPER_MAPPING.md）の静的照合であり、
すべてのcallerがその記号を通ることや、論文のすべての境界を証明するものではない。

意味論の契約監査は次を記録する。

- Q-50：正規化は縮約後の高さnuと接続定数2*c0を使い、元の高さを別に保持する。
  これは表現の契約であり、一般の実数重みの証明義務は別に残る。
- Q-86：アルゴリズム上のmissing emissionと数値入力拒否は例外型を分ける。
  有限fixtureはすべてのcallerのemissionを証明しない。
- Q-89：outer-state検査はtest-onlyに保つ。有限の性質・差分検査は、計上していない
  production検査を追加する根拠にならない。
- Q-90：大きな有限c0は実用上困難になり得るが、数学的な非停止ではない。
  任意の上限は主張しない。
- Q-91：evaluateはnormalize/orderを行う安全な入口であり、normalized/portioned入口は
  trusted normalized-IR APIである。安全な入口でも、外部のすべてのhierarchyについて
  H1/H3/H6やprotected-stateのcaller仮定を検証するわけではない。
- Q-92：radial構成にはatom-sizeとprojected-routingの前提が残る。小さいfixtureが
  無いことはcoverage境界であり、定理の反例ではない。
- protected stateは入力義務である。独立tight-arc oracleとI1–I8検査は名前付き
  fixtureを調べるが、外部のすべてのhierarchyに義務を自動付与しない。

## 数値・モデルの結果

D-13の飽和には、選択したsupport、grid、SCC、sentinel境界で有限の
integer/dyadic property根拠がある。飽和が後続の全判断を保つというcaller単位の
証明は、丸めたdoubleやD-23/D-26/D-29の全callerについて未解決である。

scalar materialization、外向き丸めdouble、multiword、UInt128、restorationは、
文書化した逸脱または限定表現である。ExactOpsはbounded exact-rational adapterを
持つisolatedな有限register prototypeであり、任意実数の実装でも既存SSSP APIの
置換でもない。現在の限定根拠はExactOps 8 tests、Estimate 3 tests、
separate-search 4 tests、core 12 testsとbuilt mutation 3/3である。target
46911208866は記録上のwhole-workflow formatting failureであり、成功gateの根拠ではない。これらは限定根拠に限る。

D-31には二つの別の義務がある。有限のlocal-window検査は、限定ケースで独立参照と
分類・counterを比較する。lookup boundはvalid Calendarとcaller invariantを前提と
する解析的な条件付き根拠である。CI gateは実装の挙動を検証できるが、その前提自体を
証明しない。caller全体の費用台帳は未解決である。

Q-43のmultiword H/jとeta/t境界には有限の境界根拠がある。uniform randomnessの
仮定と期待処理量への伝播はモデル契約に依存し、境界テストだけでは確立しない。

## 限定範囲のC1–C9行列

| 主張 | 限定した評価 | 保持する境界 |
|---|---|---|
| C1 | 未解決 | 有限traceとExactOpsは抽象比較・加算モデルと全費用台帳を閉じない。 |
| C2 | 受理済みの同一ソースgateを前提に、文書化した有限整数範囲だけ支持 | 独立oracle、tree検査、境界テストは全実数入力へ拡張しない。 |
| C3 | 未解決 | 論文の実数重みモデルの全入力を覆う証明はない。 |
| C4 | 名前付きの有限IEEE-754入力域だけ支持 | IEEE-754全体の動作は未解決。non-dyadic拒否は入力の失敗であり、丸めた結果は厳密な実数距離ではない。 |
| C5 | 名前付きの有限Mode B範囲だけ支持 | Mode B全体の正しさは未解決。閾値変更と再試行規則はfaithful Mode A実行ではない。 |
| C6 | 未解決 | 有限seed、決定的PRNG列、再試行上限は確率1停止や期待処理量を証明しない。 |
| C7 | 未解決 | validation、storage、数値処理、D-13 caller効果、D-31費用は完全な論文境界証明の外にある。 |
| C8 | 受理済みの同一VM main cohortにより条件付きで支持 | 専用machineの性能証明でも定理証明でもなく、独立artifact reviewはscoped PASS（8 artifacts、1,299 members、18 raw-to-report bridges）で完了した。 |
| C9 | native実行計画では未解決 | native頂点数は元の外側閾値を満たせず、直接部品やMode BではC9を閉じない。 |

## 実験結果

受理済みのmain cohortはrun 46928530795、attempt 1、measured source
364834b58876ebe9033d77dbc357ad01438fcaa5、analysis/protocol source
1b6a6cfc64f262144e51f2d9fb35ea5e9653ce47、code checkpointはD (`84f29361d4a0ac9cb158412ce4f337f15ed9a0ae`)である。6曲線は480 planned/attempted/finished/complete、
failed/missing/partial/interruptedは0だった。reportはraw 1,200、usable 1,200を含み、内訳は
Release 960、timed 720、warmup 240、diagnostic 240である。preregistered sizeは
100、1,000、10,000、100,000、d=2/16、graph seed 1/17/1000、order seed 20261202、
process limit 180秒、virtual-address allocation limit 6,000 MiBである。pilot allocation failure
4件はpilotのものでmainにpoolしていない。mainのfailureは0件である。

main publisher reportはartifact 15632428130（21,449,990 bytes、24 members）、run receiptの
archive SHA-256は `abbece06e2487bd549c0f9346d42ab9bee33f86b94cfd06aa46a9a3a8270aa4b` である。
6つのcurve inventory、raw record、receipt metadataを保持し、full analysisは695,272,525-byteの
memberから3,773,481 bytesへ圧縮されている。これはanalysis-onlyでありsolverを再計測していない。

各曲線は一つのVMに収めるが、曲線間では異なるホストVMを使い得る。Mode Bのsolver seed
1/17/1000は各graph seedの内側に置き、決定的アルゴリズムにsolver seed軸はない。
3つのgraph clusterによる不確実性は探索的で、VM差の影響も混ざるため、専用機の性能評価ではない。

main `fits.json`はpreregistered `times_ns.sssp` power fitである。各Release行は4 size、3 graph seed、
12 fitted observationsを使う。fit inventoryではMode Bが108 raw trials、他のfit seriesが各36 raw trialsである。95% intervalは3つのgraph-seed別exponentに対する探索的bootstrapで、
alphaはその平均であり、pooled alpha fitではない。16 diagnostic行はdiagnostic timingがRelease performance sampleでないため全てrefusedである。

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

各non-baseline timing行はfallback volumeと隣接して読む。理由別fallbackの完全版は
[analysis.json.gz.part-0001](../../results/summary/p8/multiseed/main/analysis.json.gz.part-0001)；同じmain cohortのtiming/fallback totalsと理由別aggregateは[summaries.json](../../results/summary/p8/multiseed/main/summaries.json)にある。出典と各ファイルのハッシュは
[data-manifest.json](../../results/summary/p8/multiseed/main/data-manifest.json)と[report/provenance package](../../results/summary/p8/multiseed/main/)に保持する。baseline行には
fallback shareを割り当てない。これらはaccountingとcensoringの解釈を支えるが、絶対性能順位や定理を主張しない。

fallbackは対応する診断ビルドの記録で、Release計測への計装ではない。密度、graph/solver seed、
サイズ、始点を合わせて時間と読む。理由別件数は発生回数で、領域の頂点・辺の総和は
重複を除いた入力被覆率ではない。入力で正規化した比は1を超え得るため切り詰めない。
完全版の復元手順は[アーカイブの説明](../../results/summary/p8/multiseed/README.ja.md)を参照。

受理済みpilotは48 planned/attempted/finished、44 complete、4 failed、partial/missing/interruptedは0で、
report結果はfailureのままである。analysis-only pilot replayはrun 46926710245、analysis source
`f48c7f95b49d9cdf54d0df66cf0d775969ae7b12`、verified ZIP artifact 15629244947（2,672,608 bytes、11 members）である。
replay reportは114 raw、114 usableを含み、そのうち4件がfailure recordである。Mode B fitはmillion-scale data不足、G1 bootstrapはrefusedである。

6,000 MiBはvirtual-address allocation limitでありpeak RSSではない。peak RSSは未計測であり、process receiptのtimestamp/elapsedは記録していないため、whole-process timingやconstructionの独立計測を意味しない。pilotの4 allocation failureは
limit下の記録であり、physical-memory原因は確定していない。

Gate provenance：binary/source AのC++ [CI 46914953514](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914953514)
(Debug 1684、Release 1664)と[sanitizer 46914961405](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914961405)
(1676)は成功。実行制御checkpoint Cの[CI 46923403547](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46923403547)
は成功（Python 1114 passed、2 skipped、Release interoperability 104 passed）。
[source sanitizer 46923413930](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46923413930)も成功した。
最終実行コードcheckpoint Dの[CI 46928189148](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46928189148)と
[sanitizer 46928191764](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46928191764)も成功した（Debug 1684、Release 1664、Python 1127 passed/2 skipped、Release interoperability 104 passed、sanitizer 1676）。log SHA-256は[validation.json](../../results/summary/p8/validation.json)に記録する。

計測したC++・build・benchmarkの入力はAとD/Eで同一で、DとEの実行コードも同一である。
Eでは登録文書・データ・Git属性を追加した。後続の報告・統合コミット自体を別途CI検証したSHAとは扱わない。

## ソース境界

受理契約は [p8-claims.ja.md](p8-claims.ja.md)。静的監査は
[P8-BOUNDS-AUDIT.md](../reviews/P8-BOUNDS-AUDIT.md)、
[P8-NUMERIC-MODEL.md](../reviews/P8-NUMERIC-MODEL.md)、
[P8-SEMANTIC-CONTRACTS.md](../reviews/P8-SEMANTIC-CONTRACTS.md)。mainのfit/provenance packageは `results/summary/p8/multiseed/main/` に保持し、fallbackの完全な理由別データは上記の圧縮解析へのリンクから復元できる。
歴史的なreport本文は保持し、後続の根拠はcurrent prefixに追加する。
