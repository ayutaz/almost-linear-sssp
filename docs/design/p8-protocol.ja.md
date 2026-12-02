# P8 本番マルチシード事前登録プロトコル

[English](p8-protocol.md) | **日本語** | [简体中文](p8-protocol.zh-CN.md)

本書は、pilot とその厳密な分析専用 replay の後に凍結する P8 本番計測の範囲を定める。
計画、記録規則、主張の境界だけを記載し、本番計測の性能結果は含めない。実測と fit は
GitHub Actions で行い、ローカル実行を代替手段にしない。

## 1. 範囲と主張の境界

本番研究では、7つの決定的実装と、以下の paper-experimental Mode B 設定を、
`uniform_int` の `uint64` 重みを持つ ER グラフで比較する。これは記載した hosted VM 条件下の
経験的比較であり、論文の期待計算量定理や全体的な性能を証明しない。`practical-local` は
paper-inspired 実装であり、論文アルゴリズムそのものではない。

6曲線は密度 `d ∈ {2,16}` と graph seed `G ∈ {1,17,1000}` の直積である。1曲線の全サイズ、
アルゴリズム/設定、solver seed、試行、2つの build は同一 VM に置く。曲線ごとに VM が異なる
場合があり、別 VM を同一マシンとして pool しない。

## 2. 凍結する本番設定

| 項目 | 凍結値 |
|---|---|
| グラフ種類 | `er` |
| 密度 | `2`, `16` |
| graph seed | `1`, `17`, `1000` |
| サイズ `n` | `100`, `1000`, `10000`, `100000` |
| 重み分布/型 | `uniform_int` / `uint64` |
| source 数 | `1` |
| order seed | `20261202` |
| 決定的アルゴリズム | `dijkstra-binary`, `dijkstra-4ary`, `dijkstra-fibonacci`, `dijkstra-radix`, `paper-faithful`, `paper-faithful-d1`, `practical-local` |
| Mode B のアルゴリズム/設定 | `paper-experimental` / `q03-both-forced-b64-l4` のみ |
| Mode B solver seed | `1`, `17`, `1000` |
| Release | trial 3回 + warm-up 1回 |
| Release-diag | trial 1回 + warm-up 0回 |
| process timeout | プロセス全体の deadline 180秒 |
| Linux memory cap | 6000 MiB、`RLIMIT_AS` |
| 曲線の並列数 | 同時に最大4曲線 |
| 明示的 scan 除外 | なし |

決定的アルゴリズムは、build ごと・サイズごとに1 jobを計画する。Mode B はサイズ、build、
solver seed ごとに1 jobを計画する。したがって1曲線は Release 40 job と Release-diag 40 job、
合計80 job、6曲線で480 planned jobとなる。決定的アルゴリズムの solver-seed identity は
canonical な null とする。Mode B の `setting` と `solver_seed` は identity の一部であり、完全一致が必要である。

全 planned process が成功した場合、記録は Release 960行（timed trial 720行、warm-up 240行）と
diagnostic 240行になる。これは計画上の数であり実測結果ではない。warm-up、失敗、partial prefix、
diagnostic timing を Release timing sample に混ぜない。

## 3. 予算と CI 実行

現行 runner の予算式は、1曲線あたり `80 * (180 + 10) + 900 = 16100`秒（268.33分）であり、
曲線上限350分未満である。6曲線を max-parallel 4 で実行するため、少なくとも2波になる。壁時計時間は保証しない。

checked `release` binary は diagnostics OFF で primary timing を供給する。checked `release-diag` は
診断 ON で operation counter、fallback、retry 情報を供給する。両buildは同じグラフ、source、order
seed、planned identityを使う。実測、fit、report生成は GitHub Actions で行う。本プロトコルは新しい
plot artifact を要求しない。

## 4. provenance と fail-closed 検証

計測 source と checked binary の source SHA は `364834b58876ebe9033d77dbc357ad01438fcaa5`。
checked binary archive の SHA-256 は
`fcc324509b36650aede8c7a1ff83f5c9ab660909bbf4a5be6a83a93e26dda830`、manifest の SHA-256 は
`ec7ac718a69c8635d50a0bda602b645935cc2e8642538ae2e8cce0b0b27681ab` である。

登録時には protocol commit SHA を workflow/source commit とは別に記録する。その値は登録時の
CIが供給し、自分自身を参照してはならない。計測前に Actions が provider artifact digest、元の
job artifact、checked source/binary、clean environment、保存済み canonical plan、source/run/curve/VM
nonce identity を検証する。不一致は fail closed とする。pilot の元 archive は変更せず再利用し、
ローカルで再buildしたり、黙って置換したりしない。

## 5. レコード、失敗、audit

planned attempt ごとに start/finish receipt、log、stderr、raw recordを保存する。exit 0 の partial
prefixもrawには残すが成功とは扱わない。`memory_limit`、timeout、interrupt、receipt欠落、source/build
identity不正、trial identity不完全な process は明示的な失敗またはcensored processとして残す。
auditで全attemptを説明できても、`all_complete=false` になり得る。この2つは別属性である。

reportは expected job/size/graph-seed/solver-seed identity と失敗件数を保持する。必要なサイズ、
graph seed、solver seed、source、build、trial/warm-up identityのいずれかが欠ける、または重複する場合、
timing fitを拒否する。失敗を0、補間、仮定したelapsed timeで置き換えない。

fallbackは理由ごとに元の `(n,m)` と縮約後 `(N,m')` の分母を併記する。記録された正のvolumeは
capせず、分母0または欠測は `undefined` とする。実際の operation counter と retry record は raw の
solver-seed identityを保持する。construction time は独立schema fieldがない限り `not measured` とする。

## 6. 分析と不確実性

primary scaling fitは成功した Release trial rowだけを使い、4サイズと全planned graph/solver/trial/source
identityを要求する。統計は median、mean、p95、標準偏差（母標準偏差 `ddof=0`）、`n`、min、max を報告する。
p95は順序統計量の線形補間とし、少数標本では参考値に留める。warm-up、失敗、partial、diagnostic rowは
timing統計から除く。

集約はnestedにする。まずsolver seed内でtrial medianを取り、次にgraph seed内でsolver-seed medianを取り、
最後にgraph-seed curveをfitする。solver seedはnestedであり、graph軸とsolver軸をpoolしない。graph-seed
bootstrapは3つのgraph seedを独立clusterとするが、各曲線をhosted VMで計測するため exploratory であり、
VM効果とgraph clusterがconfoundする。clusterが足りないfitまたはbootstrapは明示的に拒否する。

`release-diag` の timing は Release performance sampleではない。表示する場合も観測用に限り、diagnosticは
full operation counter、fallback-by-reason、retry recordとして別集計する。diagnostic timingをprimary fitに使わない。

## 7. pilot の根拠と境界

元の pilot は workflow run `46914954660`。48 planned/attempted/finished、44 complete、4 failed で終了した。
4件はすべて Mode B、`n=1000000`、graph seed 1、solver seed 1/17、Release と Release-diag の両方であり、
allocation failureかつtiming nullだった。元reportは `inventory.curve` 欠落で失敗した。

厳密な分析専用 replay `46926710245` は analysis source
`f48c7f95b49d9cdf54d0df66cf0d775969ae7b12` で成功し、114 raw、114 usable、4 failure recordを保持した。
元inventoryとreplay inventoryのSHA-256は同じ
`AEBB35733907711D72C5C85F1B34B537A2AC5747B78CCBFF4D462B4EA376C1E7` である。replayは新しい計測ではない。
graph seedが1つだけのため、graph-cluster bootstrapはすべて拒否された。Mode B Release fitは `n=1000000`
の欠測で拒否され、diagnostic timing fitは設計どおり拒否された。

他の3つのMode B設定（`q03-outer-forced-b64`、`q03-both-forced-b1024-l31`、`q03-scaled-L3-L2`）は
codebaseに残すが、本研究の範囲外とする。失敗に改名したり削除したりしない。`n=1000000` の pilot失敗も
archiveに残し、事前登録した本番範囲外として扱う。本書は論文の完全再現を主張しない。

## 8. 登録と完了ゲート

計測前に、受理済みのpilot/replay、バイナリの正確なsourceのCI/sanitizer、登録済みplan、
提供元バイトのreuse検証、曲線ごとのbudget checkを要求する。新しい実行制御のfull gateは計測と並行できるが、
統合はその正確なチェックポイントのCIとsanitizerの成功を待つ。6本番曲線は実行後にauditする。
実際のfitはすべてActionsで行い、raw artifact、receipt、inventory、失敗/拒否summary、provenanceを保存する。
