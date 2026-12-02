# 再現の報告書

[English](reproduction.md) | **日本語** | [简体中文](reproduction.zh-CN.md)

## P8の追加調査（2026-12-03）

P8の修正と有限範囲のモデル・入力契約の検証は[限定した結果報告](p8-results.ja.md)にまとめた。事前登録した本実験と最終CI/sanitizerはGitHub Actionsで成功し、本実験480プロセスは全件完了、失敗・欠落0件だった。受理済み予備実験と100万頂点の失敗4件は別に保持する。一般実数の正しさ、停止性、実装全体の期待計算量の義務は未解決で、論文の完全再現は確立していない。

## 従来の標準実験の評価（2026-12-02、解析完了）

計画した原点・calendar、外向き double gap（D-35）、uint64 の広いスケールキー（D-36）の
修正をローカルに統合した。正当性の実測根拠と限界は[検証記録](correctness-review.ja.md)に
まとめた。統合2c44d5dは ci 46726448088 / sanitizer 46726454516、実ツール修正2cf8cebは
ci 46733989041 / sanitizer 46733996187に成功し、C++/build入力は同じである。
Debug Pythonは988件成功・条件付きスキップ2件、Release連携は104件成功・スキップなし。

| Mode | 現在の動作 | 結果が示せる範囲 |
|---|---|---|
| A | 実現可能な入力で `paper-faithful` は記録付き走査基本ケース、`paper-faithful-d1` はD-1 heap版を使う | 基本ケースと前処理・木復元の費用。この大きさでは外側の構築に到達しない |
| B | `paper-experimental` をQ-03の名前付き4設定とsolver seed記録付きで登録。閾値を変えて共通構築を動かす | その設定と受理入力の結果。拒否入力を参照解に置き換えない |
| C | `practical-local` はuint64用に登録され、direct/trivial fallbackを記録する | 論文の計算量を主張しない実用アルゴリズム |
| Baselines | Dijkstra 4種類を計測し、Bellman–Fordはoracleとして残す | 独立した比較であり、未実装の論文要素の代用品にはしない |

### 実装と検証の範囲

現在の[対応表](../PAPER_MAPPING.ja.md)の構成要素 92 行は下表の分類を保持する。
別の閾値表 16 行は含めず、TODO は 0 行である。VERIFIED は記録された独立参照・性質テストを意味し、
各行の範囲と逸脱は残る。VERIFIED のうち 2 行は基本分岐だけを対象にする。
GREEN は現在も反例が未修正という意味に限らず、不十分な検証や数値・モデル上の制約も示す。
これらは確信度の百分率や、定理の証明ではない。

| 範囲 | 行数 | VERIFIED | GREEN | DEVIATES |
|---|---:|---:|---:|---:|
| Sec 1–2 | 6 | 1 | 5 | 0 |
| Sec 3 | 15 | 8 | 7 | 0 |
| Sec 4 | 11 | 0 | 11 | 0 |
| Sec 5 | 23 | 18 | 5 | 0 |
| Sec 6 | 12 | 7 | 5 | 0 |
| Sec 7 | 13 | 13 | 0 | 0 |
| Sec 8 | 12 | 6 | 5 | 1 |
| **合計** | **92** | **53** | **38** | **1** |

D の台帳はこの状態の件数とは別である。新しい D-35 は double gap を外向きに丸め、
記録された過小評価の反例を解消する一方、評価器の仕事量を増やす場合がある。
D-36 は有効な AuxGraph 境界で uint64 の補助 calendar・outer 座標を UInt128 に保つ。
再構成の仕事量・記憶量が増え、上流の表現上の制約は残る。どちらも opaque-real モデル外の数値表現である。
D-1 はモード A の heap 変種の基本ケースの上界を変え、モード B は閾値を変更する。
それらの実測動作は元の定理を証明しない。修正検査と未解決の論点は
[現在の正しさの根拠](correctness-review.ja.md)を参照。

### 標準計測

標準 Actions [46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109)を
ゲート成功済みの厳密なソース2cf8cebで計測し、32計測ジョブすべてが終了した。その後report jobはhosted runnerの通信断で失敗した。計画範囲は8系統、可変整数重み3分布と
2系統固有の組み込み重み、family/weight/degreeが異なる32曲線である。公称サイズは
100、1000、10000、100000、1000000。同じ曲線の全アルゴリズム・設定・両検証済みビルドを1台のVMで実行した。
計画・試行・終了は3456プロセス、完了3130件、失敗326件（6000MiB仮想アドレス空間上限下のexit 5割り当て失敗262件、exit 124のプロセスtimeout 64件）である。
部分完了・中断・未記録は0件で、明示的なサイズ除外64件は別に扱う。workflowは各プロセス120秒・6000MiBを上限とし、失敗や不完全なプロセスも台帳に残す。

時間は診断OFFのReleaseで、2始点それぞれwarm-up 1回と5試行。操作数は別の診断ON
ビルドで各始点3試行。グラフ生成と検証はsolver時間の外、end-to-endにはsolverの前処理と
木の段階を含める。参照runnerはbinary-heap Dijkstraと整数の厳密な最短路木証明を使う。
独立Bellman–Ford/有理数のテスト証拠は別に扱う。公称時間標本10件は裾の基準20件未満なので、
p95は参考値となる。solver RNG seed 1に条件付けた時間であり、乱数seedをまたぐ期待時間の
実験ではない。

全標準データの解析を完了した。解析専用の[run 46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251)、attempt 1は、解析ソース `de5ef23119964345ef75ea0ceb362b5e563aa913` を使い、計測ソース `2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c` / run 46740690109 / attempt 1の元の32成果物を再監査した。再計測やattemptの混在はない。新しい32台帳は元の内容と一致し、検証済みバイナリのZIP・tar・メンバーと内部6ファイルのhashも照合した。再解析中にバイナリは実行していない。

[スケーリング報告](scaling.ja.md)に実際の観測、モデル係数、不確実性、明示的な当てはめ拒否を掲載した。計算済みCSV全7件は[解析パッケージ](../../results/summary/standard/analysis/README.ja.md)に全量保存し、元バイトのhash、列、論理行、引用符内の改行を保持する。bootstrapは10000回・seed 20261127のままである。事前に選んだER/constant/d4の比較は11設定すべてを含む。小さい閾値のMode B 2設定は完全な時間サイズが3点のみで、時間の当てはめを拒否した。診断側の4サイズでRelease観測を埋めていない。

これはgraph seed 1・solver seed 1に条件付けたGitHub共有VM上の探索的観測であり、専用機の性能判断や期待時間の定理の主張には使わない。実行可能なサイズのMode Aはbase caseの計測であり、Mode Bは閾値を変更している。理由別fallback量と元グラフ・縮約後の分母を結果に併記する。

元のreport job 143117586614はrunner通信断後に失敗し、原因は未特定のままである。最初の再解析46792118142も、監査・解析前の起動時に `ModuleNotFoundError: bench` で失敗した。両失敗は記録に残す。修正した解析ソースは関連portableテスト170件、通常CI 46792835194、sanitizer 46792839352、実データ再解析に成功し、`a94ae65`で統合した。[独立エージェントの契約レビュー](../../results/summary/standard/analysis/contract-review.json)は解析・再実行の正しさに範囲を限定し、人間のレビュー、科学的性能の認証、定理の証明を意味しない。

### 検証とレビュー

coverage 68277c2 / 46743115824は全1650件のCTestに成功し、src/paperの重複除外実行可能行
10791中10268（95.15%）を確定した。未実行523行を残す。全マッピングも分母に含め、実測
profileにない追加のpaper行はゼロ。全体のhash警告214件は隠さない。
[未実行箇所と出典](correctness-review.ja.md#確定した重複除外行カバレッジ)を参照。
非dyadicなdoubleの拒否、数値・modelの偏差、outer t=1などの制約は[論点台帳](../research/open-questions.ja.md)に残す。
別の[独立エージェントレビュー](../reviews/P4-REVIEW-outer-mode-b-20261202.md)は、固定ソース
`eb0ae581dd6dc2228fa3c6c03cdbb53f39f4a9e0`のSec 8.2/8.3全体、Q-03の4設定、D-35/D-36に
範囲を限定したPASSを記録した。タスク46779867270は元テスト11/11・復元後11/11に成功し、
実際にビルドした変異4/4を検出して元のhashへ復元した。同一ソースのci46779866161（8ジョブ）と
sanitizer46779870205（4ジョブ）はともに成功し、検証したソースをf1bd2b0で統合した。
過去の2/4・3/4試行は変異検査の失敗として専用報告に残す。これはエージェントのレビューであり、
人間のレビューや全入力の証明ではない。過去のレビュー判定は元のスナップショットに属する。

### 初期の曲線チェックポイント（過去の記録）

`ba--constant--d16`、ソース2cf8ceb / run 46740690109 / artifact 15542291977：
計画・実行・終了は108プロセス、全ラウンド完了98件、メモリ制限失敗10件、部分出力・中断・
欠落はゼロ。100万頂点の走査版2ジョブの明示的除外は別である。監査済みデータはwarm-upを
含む成功レコード882件と時間なしの失敗10件。採用可能な非warm-up観測は時間490件、診断294件。
11種類のアルゴリズム・設定すべてで、100～100000を含む4サイズ以上の両ビルドが揃った。
32曲線全体の完了や、当てはめ結果を意味するものではない。

n=1000000ではpractical-localとMode B 4設定が両ビルドとも、`ulimit -v`による仮想アドレス
空間6000MiBの上限で失敗した。peak RSSの値やsolver単体の必要メモリ量を測ったものではない。
VMはAMD EPYC 7763、logical 4 / physical 2 cores、Ubuntu 26.04.1 LTS /
Linux 7.0.0-1020-azureを報告した。電源・温度制限の情報は不明。archiveのsource/cleanと
ビルドファイル6件のhashを照合した。

### 全曲線のプロセス台帳チェックポイント

[対象条件の manifest](../../results/summary/standard/cohort.json) は同じ source/run/attempt の
32 曲線すべてを確認済みである。計画・試行・終了は 3456 プロセス、完了 3130 件、失敗 326 件
（仮想アドレス上限下の割り当て失敗 exit 5 が 262 件、timeout exit 124 が 64 件）で、
部分出力・中断・欠落はゼロ。64 件の明示的なサイズ除外は別に扱う。元の再監査は成功したが、その後report jobが失敗した。
これらはプロセス・実行件数の記録であり、当てはめ済みの時間ではない。

各 inventory は artifact 内の元のバイトを保ち、SHA256 と archive ID/hash を併記する。
32 曲線すべての ZIP digest は GitHub 公表値と一致し、保存した inventory のバイト列も一致する。
[binary manifest](../../results/summary/standard/binary-manifest.json) は検証対象のファイル 6 件の hash を保存し、
保存した archive 内で 6 件とも独立に再照合した。ローカルでバイナリは実行していない。
別途計算した結果は完了済みの[スケーリング報告](scaling.ja.md)を参照。

## 保存した下書きと中間チェックポイント

以下は元の6a54f66スナップショットと、その後のチェックポイントメモを保存したものである。
未完了状態や空の結果表は当時の状態を示す。現在の状態は上の評価を参照し、スナップショット
本文は変更せず保持する。

## 2026-11-30 のスナップショット後の重要な変化メモ

2026-12-02 時点で、原点の飽和 (382fe33、検証 cb795f8、ci 46668717385 / sanitizer 46668724620) とカレンダー補助量のあふれ (b80166f、検証 e2f2f61、ci 46669499057 / sanitizer 46669507887) は公開 main e7c63e8 に入っています。double の gap の丸め (46f8f18、検証 a9560bd) は厳密参照 600 回を含む対象 26 項目、完全 ci 46681686728、sanitizer 46681696574 が成功し、ローカル main 2e2fe4e に統合しました (D-35、ADR 0009)。統合後 main の公開・検証は未完了です。Alg 7/8 の広いスケールキーは未完了で、128-bit 基本処理 64cbc25 は対象 134 項目、完全 ci 46684272252 / sanitizer 46684279426 が成功し、ローカル cbc6630 に統合済みです。測定準備 132a679 は ci 46672965164 と sanitizer 46672974662 が成功し、ローカル統合済みです。Mode B の作業版 e0c84b4 は 95 項目 (4 設定・全生成器・solver 20 seeds・2 重み型・クラスタ・既存 Q-63/64) が成功し、拡張テスト ddb6b3e は完全 ci 46691984229 と sanitizer 46691992397 も成功し、ローカル 7ac801d に統合済みです。一時的な欠陥の検出は 3/3 でした。PL-10 は検証済み返却 134 件と拒否 6 件で、140 件成功とは数えません。以下の本文は以前のスナップショットを保持しています。標準ベンチは未計測で、smoke 46680753730 は処理系の確認だけです。ユーザーの指定により、今後の時間は GitHub Actions 共有 VM の探索的観測と明記し、専用機の性能や理論の証拠とはしません。

対象検査の続報 (完全ゲートは未完了): 42383f2 / Actions 46707103402 は広いキー・範囲の 12 項目が成功し、表現可能な 2^62 の経路、PL-7/PL-11、真に範囲外の物理距離の拒否を含みます。f7a91f7 / Actions 46707293822 は 395 候補中 300 件に実際の unaligned ブロックがあることを確認し、候補ごとに 3 始点、計 1,185 回の厳密な距離・木の検証を完了しました。厳密な P=1 の経路名で Sec 8.2 を分離しており、NameRoutes の乱択探索の試験ではありません。評価器・親の欠陥は 2/2 を検出し、元のソースハッシュに復元しています。double の厳密参照は 600 評価・13,096 頂点評価で最大相対誤差 4.39043e-16、ホップ数に基づく許容誤差は変更していません。Mode B の計測器登録 (79087f9、ci 46707632965 / sanitizer 46707639532) とカバレッジ集計の準備 (7002050、ci 46704429788 / sanitizer 46704437143) は完全ゲートが成功し、ローカル統合済みです。標準計時と最終プロジェクトのカバレッジは未計測です。

SC-14 の完了: f7a91f7 は完全 ci 46708286668 と sanitizer 46708293153 が成功し、ローカル c0f9abf に統合しました。上記の対象検査のみという記載は前のチェックポイントです。統合ソースの検証と最終カバレッジは別に扱います。

広いキーの完了: d328081 は 46718600103 の55項目を両フェーズで通過し、完全 ci 46718598483 と sanitizer 46718603875 が成功、ローカル 747e769 に統合しました。有効な AuxGraph の uint64 境界で T' の元の辺から厳密な R を再構成し、UInt128 のキー・座標で scaled J と記録を Sec 8 まで保ちます (D-36 / ADR 0010)。従来の D-20 の整数カレンダー制限は置き換えました。上流の projected routing と double の拒否条件は制約として残り、統合ソースの検証、最終カバレッジ、標準計時は未完了です。

**状態：タスク P6-REPORT の下書き。** 構成と、確定した内容は書いてあります。計測の結果は、すべて
`not measured`(未計測)です。この報告書には推定の数値はありません。

対象：`main` の 6a54f66(2026-11-30)。コードの最後の変更も 6a54f66 です。書いた時点では、その push の
CI はまだ回っている途中でした。
出どころ：`docs/PAPER_MAPPING.md`(Status の列と D の表)、
`docs/research/open-questions.md`、`docs/TASKS.md`、`docs/PROGRESS.md`、`docs/reviews/`、
`docs/design/benchmark_protocol.md`。以下の状態は `PAPER_MAPPING.md` から写したものです。状態が
変わったら、該当する節を作り直します。タスクのブランチにだけある作業は、この報告書の結果では
ありません。7.3 に状態だけを載せます。

## 1. 対象

- 論文："Linear Single-Source Shortest Path, Almost"(Gholami, Hajiaghayi)、arXiv:2611.34911、**v1 のみ**。
  範囲：有限で非負の実数の重みを持つ無向グラフの SSSP。主張する期待時間は O(m + n log log log n)。
  後の版が出ても、それに従う前に ADR が要ります。
- 論文は再配布できません(arXiv の非独占ライセンス、ADR 0005)。リポジトリには入っていません。
  この報告書は、節、補題、アルゴリズム、行の番号(手元のテキスト抽出の `l.NNN`)だけで論文を示し、
  文章は引用しません。
- このプロジェクトは、アルゴリズムを3つのモードで実装しています(ADR 0003、2.1 節)。基準の実装
  (Dijkstra の各種、Bellman–Ford の oracle)は `src/baseline/` にあります。
- **外側の構成(Algorithm 8 l.8–17)を含め、論文の部品はすべて `main` にあります**
  (P3-OUTER-PIPELINE)。ただし、論文どおりの定数では外側の構成に入りません。外側の閾値
  N > L_N^64 は N < 2^64 のどの N でも成り立たないので、Mode A は必ず、記録を残して基本の場合
  (Algorithm 8 l.4–7)に進みます。外側の構成が動くのは、閾値を下げた Mode B(D-7)だけです。
  5 節を見てください。

## 2. 再現したもの

### 2.1 モードと、それぞれが動かすもの

| モード | ディレクトリ | 中身 | 外側の構成(Alg 8 l.8–17) | ベンチマークの名前 |
|---|---|---|---|---|
| A、paper-faithful | `src/paper/` | 論文の手順だけを、論文の閾値と定数のまま実装。逸脱は記録する(3 節) | 実装済みで、論文の定数のまま組み込まれている(Q-04)。ただし N < 2^64 では入らない。どの呼び出しも基本の場合に進み、`FallbackRecord` を残す | `paper-faithful`(走査版の基本の場合)、`paper-faithful-d1`(D-1、二分ヒープ版の基本の場合) |
| B、paper-experimental | `src/experimental/paper_experimental/` | Mode A と同じ共有のコード(実装は1つ、Q-04)。時間にだけ効く定数を `PaperParams` で変える：閾値と区切りの大きさ(D-7)、NameRoutes の係数(D-17)、再試行の上限(D-10)。局所の変種 D-8 と D-11。正しさに効く定数は変えられない | `PaperParams` で強制したときに動く。Q-03 の名前つきの閾値の組(`q03_threshold_settings`、P5-EXP-THRESHOLDS)で、現実的な大きさでも外側の構成と局所の radial の構成が動く。通った分岐は Diagnostics に記録する(`mode_b.branch.*`、`mode_b.local.*`)。正しさを確かめられない入力は失敗とし、ほかの探索で置き換えない | `paper-experimental` はスキーマ上の予約名。`main` のベンチマークの runner には**登録されていない** |
| C、practical-optimized | `src/experimental/practical/` | `practical-local`(`practical::local_sssp`)：局所の階層と Evaluate の上に作った実用の SSSP。論文のアルゴリズムではない。外側の構成を持たず、Theorem 1 の計算量も主張しない | なし | `practical-local`(runner では uint64 のみ) |

Mode B の結果は「論文のアルゴリズム」の結果ではありません。D-7 は閾値を変え、D-7 のもとでは
線形の主張が成り立ちません(`PAPER_MAPPING.md` の D-7)。Mode C には論文に無い手順があります。
この報告書では、どちらも論文の再現とは呼びません。

### 2.2 部品のまとめ

状態の用語(`PAPER_MAPPING.md` から)：VERIFIED = 独立の oracle との差分テスト(SSSP 全体では、
最短経路木の検証も)と、部品では性質テスト。GREEN = 単体テストは通るが、VERIFIED の条件を満たして
いない(既知の誤りによる場合がある、2.3)。DEVIATES = 記録した逸脱のもとで実装済み。TODO = 未実装。
「Mode」は部品を含むモード(「A, B」は Mode A と Mode B で共有、ADR 0003)。

2.5 の 92 行の合計：VERIFIED 53(「base branch only」の 2 を含む)、GREEN 38、DEVIATES 1、
TODO 0。閾値の表(`PAPER_MAPPING.md` の 2 節)は 2.5 では繰り返さず、下の表の最後の行で数えます：
16 行で、P5-EXP-THRESHOLDS で加わった Mode B の閾値の設定の行(GREEN)を含みます。16 行のうち1行は
状態が分かれている(fib_heap は GREEN、mst、forest_queries、split_findmin は VERIFIED)ので、2つの
列には数えていません。

| 節 | 行数 | VERIFIED | GREEN | DEVIATES |
|---|---|---|---|---|
| Sec 1–2 | 6 | 1(base branch only) | 5 | 0 |
| Sec 3 | 15 | 8 | 7 | 0 |
| Sec 4 | 11 | 0 | 11 | 0 |
| Sec 5 | 23 | 18 | 5 | 0 |
| Sec 6 | 12 | 7 | 5 | 0 |
| Sec 7 | 13 | 13 | 0 | 0 |
| Sec 8 | 12 | 6(うち 1 は base branch only) | 5 | 1 |
| 閾値の表(`PAPER_MAPPING.md` の 2 節) | 16 | 2 | 13 | 0 |

独立のレビュー(判定はレビュー担当が記録したとおり。修正の後に、レビューはやり直していません)：

| 節 | レビューの報告 | レビューの判定 | `main` での指摘の扱い |
|---|---|---|---|
| Sec 1–2 | なし | 該当なし | Sec 2 の項目は、下の owner-model のレビューが扱っている |
| Sec 3 | `docs/reviews/P4-REVIEW-owner-model.md` | FAIL(契約の違反が1件、誤った値は見つからず) | Sec 6–7 の行を見る |
| Sec 4 | `docs/reviews/P4-REVIEW-hierarchy.md` | FAIL | F-1(double の隙間、誤った距離)と F-4(uint64 の原点の規則、正しい入力で `logic_error`)は未解決。F-2 と F-3(不正な入力のみ)は P3-NORMALIZE-INVALID で修正 |
| Sec 5 | `docs/reviews/P4-REVIEW-local.md` | FAIL | 反例 1(`overflow_error`)：Q-83 は決定済み、P3-EVAL-RANGE-COPIES で修正(`main` の e031252)。反例 2(double の Evaluate が真の距離より小さい)：P3-EVAL-DOUBLE-ROUNDING は未着手 |
| Sec 6–7 | `docs/reviews/P4-REVIEW-owner-model.md` | FAIL(同じ報告) | F-1(D-20 のカレンダーが、示した範囲の中で例外を投げる)：修正の P3-CALENDAR-SCALE-OVERFLOW は `main` に無い。F-2：Q-81 で決定。F-3(double の半径の判定)：P3-ESTIMATE-RADIUS-DOUBLE で修正 |
| Sec 8 | `docs/reviews/P4-REVIEW-outer.md` | 公開の入口と基本の場合の経路は PASS(552b3de でレビュー) | 項目 10 と 12(Sec 8.1 の double の削除の判定)は P3-OUTER-DELETE-DOUBLE で修正。項目 16 は Q-82。外側のパイプライン(Alg 8 l.8–17)と Sec 8.2 の組み立ては範囲外で、独立のレビューはまだ無い |

### 2.3 既知の誤りがある部品(GREEN)

| 部品 | 誤り | タスク |
|---|---|---|
| Sec 4.2、Lemma 4.4 と Lemma 4.5 | double の隙間の丸めで、誤った距離が出る(P4-REVIEW-hierarchy F-1) | P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3(l.781–832)スロット、期限、run | uint64 で飽和した原点の比較が、正しい入力で `std::logic_error` を投げる(P4-REVIEW-hierarchy F-4) | P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3、Algorithm 2 Scan | P4-REVIEW-local 反例 2 の double の誤りの出どころと疑われる(根本の原因は未確認)。F-4 | P3-EVAL-DOUBLE-ROUNDING、P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3、Algorithm 3 Evaluate | 精度いっぱいの double で誤った値(真の距離より小さい)を返す(P4-REVIEW-local 反例 2)。F-4。この2つのため、行は GREEN のまま。(反例 1、つまりどの d[u]+w も収まるのに範囲の外の状態の複製が `overflow_error` を出す件(Q-83)は、`main` の e031252 で修正済み) | P3-EVAL-DOUBLE-ROUNDING、P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3、Lemma 4.6 | double の隙間の丸めで、誤った距離が出る(F-1) | P3-EVAL-DOUBLE-ROUNDING |
| Sec 8.2 と Lemma 8.4 | 揃っていない入力では、距離を端から端まで確かめていない(Q-79、Open) | P4-SC14-UNALIGNED |
| Sec 8.3、Algorithm 8 l.8–17 外側の構成 | 距離が収まる入力でも、D-20 がカレンダーの補助の量で例外を投げる(最小の反例：2^55 の辺1本、b = 3)。オーバーフローの規則に反する(Q-85) | P3-CALENDAR-SCALE-OVERFLOW。max R ≥ 2^56 には P3-WIDE-SCALED-KEYS |

誤った値が知られているのは `double` だけです(Sec 4)。uint64 では誤った値は見つかっていません。
uint64 の誤りは、正しい入力での例外です。ほかの GREEN の行には既知の誤りはありません。理由は
2.5 の最後の列にあります。

### 2.4 前の下書きから `main` に入ったもの

| タスク | 論文の箇所 | 変更 | 状態への影響 | `docs/TASKS.md` でのタスクの状態 |
|---|---|---|---|---|
| P3-OUTER-PIPELINE | Alg 8 l.8–17 | 外側の構成 `outer_construction`(`src/paper/outer/shortest_paths`)。Mode A は論文の定数で組み込み(到達しない)、Mode B は `PaperParams` で強制。差分テスト PL-4–PL-11 を Bellman–Ford と基準の Dijkstra に対して実施 | TODO → GREEN(D-20、2.3) | DONE(b9a3f76、ci 45979821820 と sanitizer 45979821739 は成功) |
| P4-SANITIZER | — | sanitizer の preset で全テストを実行。Mode B で外側を強制するテスト `tests/differential/paper_experimental/test_outer_forced_vs_dijkstra.cpp` を含む | — | DONE(b9a3f76 の sanitizer 45979821739：成功) |
| P3-OUTER-DELETE-DOUBLE | Sec 8.1 l.1967 | double の削除の判定を厳密に(誤差の無い展開)。`overflow_error` を出さない。D-32 | Sec 8.1 と Lemma 8.1：GREEN → VERIFIED | DONE(09d7e58。`main` 8133b84 の ci 46333107912 と sanitizer 46333107955 は成功) |
| P3-ESTIMATE-RADIUS-DOUBLE | Sec 6.2、Alg 6 | double の半径の判定で、2 のべきの倍数を(値, 指数)の組で持つ。uint64 で 2^64 に達したときの例外(Q-81)はテストで固定 | Estimate は VERIFIED のまま | DONE(2d65d96。`main` 8133b84 の ci 46333107912 と sanitizer 46333107955 は成功) |
| P3-NORMALIZE-INVALID | Sec 4.1、Def 4.1 l.656 | `normalize` が不正な弧とリンクの長さを `std::invalid_argument` で拒む。D-33、D-34。Q-90、Q-91 を新設 | Lemma 4.3 は GREEN のまま | DONE(8133b84。ci 46333107912 と sanitizer 46333107955 は成功) |
| P4-PROPERTY-EVAL | Sec 4.3 | Evaluate の不変条件 I1–I8 を、種を固定した性質テストで確かめる。縮小と Scan の順序の確認つき(`tests/property/paper/test_evaluate_invariants_property.cpp`) | Sec 4 の行は GREEN のまま(2.3 の誤り) | DONE(d0bd0cf。`main` 8133b84 の ci 46333107912 と sanitizer 46333107955 は成功) |
| P5-EXP-THRESHOLDS | Sec 2 l.286、Alg 4 l.2、Alg 8 l.4、Sec 5.4 l.1206(Mode B) | Q-03 の名前つきの閾値の組(`src/experimental/paper_experimental/thresholds.hpp: q03_threshold_settings`)で、Mode B の外側の構成と局所の radial の構成が動く。通った分岐は Diagnostics に記録する。差分テスト `tests/differential/paper_experimental/test_thresholds_vs_bellman_ford.cpp` で Bellman–Ford と `verify_sssp` に対して確かめる | 閾値の表に Mode B の閾値の設定の行を追加：GREEN(性質テストはまだ無い) | DONE(7214201。push の ci 46338916012 は成功。sanitizer の証跡はブランチの 46333261653) |
| P3-EVAL-RANGE-COPIES | Sec 4.3、Alg 2 l.11、Alg 8 l.15 | Q-83 と Q-84 の実装：範囲の外の申し出だけを受けた状態の複製は、値の無いままにする。`overflow_error` は、どの複製にも値が無い頂点だけに出す。回帰テスト `tests/regression/test_evaluate_range_copies.cpp`(`20261127-evaluate-range-copies`) | Evaluate は GREEN のまま(double の丸めと原点の飽和が残る) | IN_PROGRESS(e031252 で統合、`main` の push 6a54f66 の CI 待ち) |
| P4-PROPERTY-OUTER | Sec 8.1、Lemma 8.1 と Lemma 8.3 | Lemma 8.1 の振れ幅と、小さな入力すべてでの SCC の一致による Lemma 8.3 の性質テスト(`tests/property/paper/test_lemma81_swing_property.cpp`、`tests/property/paper/test_lemma83_exhaustive_property.cpp`)。遅いケースは 150 秒未満の項目に分割 | Lemma 8.1 と Lemma 8.3 は VERIFIED のまま | IN_PROGRESS(6a54f66 で統合、その push の CI 待ち) |

前の下書きの後に `PAPER_MAPPING.md` で変わったこと：Sec 4.3 のスロットと Lemma 4.6 は、VERIFIED
から GREEN に戻りました(レビューの指摘 F-1、F-4)。

### 2.5 部品の表

`PAPER_MAPPING.md` の 1 節の行から作りました。行ごとの根拠は、各小節の「テスト」と「レビュー」の
行と、`docs/PAPER_MAPPING.md` の行の全体にあります。最後の列の「未達」は、VERIFIED の条件をまだ
満たしておらず、既知の誤りも無いという意味です。

#### Sec 1–2 主定理と準備

テスト：単体、性質、差分(Theorem 1、基本の分岐)。レビュー：Sec 2 の項目は `reviews/P4-REVIEW-owner-model.md`(PASS)。

| 論文の項目 | Mode | Status | GREEN の理由、またはタスク |
|---|---|---|---|
| Sec 1, Theorem 1 (l.91, proof l.2160) | A | VERIFIED (base branch only) | Mode A は N < 2^64 のどの N でも基本の分岐に進む |
| Sec 2, l.284: L_k と τ(k) | A | GREEN | 未達(単体テスト) |
| Sec 2, l.286–290: 大きさの仮定 | A, B | GREEN | 未達(単体テスト) |
| Sec 2, l.292–300: 実数の計算モデル | A, B | GREEN | 未達(単体テスト) |
| Sec 2, l.301–306: 整数の語の演算 | A, B | GREEN | 未達(総当たりの参照との単体テスト) |
| Sec 2, l.307–310: 乱数 | A, B | GREEN | 未達(単体テスト) |

#### Sec 3 基本の部品

テスト：単体、差分、性質(参照の構造はテストの中に書く)。レビュー：`reviews/P4-REVIEW-owner-model.md`。

| 論文の項目 | Mode | Status | GREEN の理由、またはタスク |
|---|---|---|---|
| Sec 3.1, Lemma 3.1 (l.336) | A, B | GREEN | 未達(標準ライブラリの参照との単体テスト) |
| Sec 3.1, Lemma 3.2 (l.351) | A, B | GREEN | 未達(Floyd–Warshall との単体テスト) |
| Sec 3.2, Lemma 3.3 (l.409) | A, B | GREEN | 未達(単体テスト) |
| Sec 3.2, Algorithm 1 (l.376) + Lemma 3.4 (l.437) | A, B | GREEN | 未達(単体テスト) |
| Sec 3.2, Lemma 3.5 (l.457) | A, B | VERIFIED |  |
| (補足、01-A12。論文には無い)非連結な入力の全域森 | A(補足) | VERIFIED |  |
| Sec 3.3 / Lemma 3.5 の利用：順序つきの併合の事象 | A, B | GREEN | 未達(参照との単体テスト) |
| Alg 4 l.4, Alg 5 l.4, Alg 8 l.5: 頂点の組ごとの最も軽い辺 | A, B | GREEN | 未達(`std::map` の参照との単体テスト) |
| Sec 3.3, Lemma 3.6 (l.481) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.7 (l.521) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.8 (l.550) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.9 (l.570) | A, B | VERIFIED |  |
| Sec 3.5, Lemma 3.10 (l.592) | A, B | VERIFIED |  |
| Sec 3.5, Lemma 3.11 (l.625) | A, B | VERIFIED |  |
| (テストの支え。論文には無い)参照用の split–findmin | A(テストの支え) | GREEN | テストの支えのみ |

#### Sec 4 順序つき階層の評価

テスト：単体(手で追った例)、Dijkstra / Floyd–Warshall との差分、性質(I1–I8、Lemma 4.7 の上界)、回帰。レビュー：`reviews/P4-REVIEW-hierarchy.md`(FAIL、2.2 と 2.3)。

| 論文の項目 | Mode | Status | GREEN の理由、またはタスク |
|---|---|---|---|
| Sec 4, Definition 4.1 (l.646) | A, B | GREEN | 未達(検査器の単体テスト) |
| Sec 4, Definition 4.2 (l.659) | A, B | GREEN (validation) | テストの oracle `protected_states` が `main` に無い |
| (補足)参照の階層：閾値ごとの SCC(02 §2.11) | A(テストの支え) | GREEN | テストの支えのみ |
| Sec 4.1, Lemma 4.3 (l.674, l.690) | A, B | GREEN | 未達。入力の検査 D-33、D-34(P3-NORMALIZE-INVALID)。Q-90、Q-91 は未解決 |
| Sec 4.2, Lemma 4.4 (l.731) | A, B | GREEN | 既知の誤り：double の隙間の丸め(F-1)。タスク：P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.2, Lemma 4.5 (l.758) | A, B | GREEN | 既知の誤り：Lemma 4.4 と同じ。タスク：P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3 (l.781–832): スロット、期限、run、補いの申し出 | A, B | GREEN | 既知の誤り：uint64 で飽和した原点の比較(F-4)。タスク：P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Algorithm 2 (l.834) Scan | A, B | GREEN | double の誤りの出どころと疑われる(反例 2)。F-4。タスク：P3-EVAL-DOUBLE-ROUNDING、P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Algorithm 3 (l.866) Evaluate | A, B | GREEN | 既知の誤り：double の誤った値(反例 2)、F-4。この2つのため GREEN のまま。範囲の外の複製(Q-83)は e031252 で修正済み。タスク：P3-EVAL-DOUBLE-ROUNDING、P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Lemma 4.6 (l.885) | A, B | GREEN | 既知の誤り：double の隙間の丸め(F-1)。タスク：P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3, Lemma 4.7 (l.922) | A, B | GREEN | 未達(仕事量は数えるが、実行時間は未計測) |

#### Sec 5 局所の階層

テスト：単体、差分、性質、回帰。レビュー：`reviews/P4-REVIEW-local.md`(FAIL、2.2)。

| 論文の項目 | Mode | Status | GREEN の理由、またはタスク |
|---|---|---|---|
| Sec 5.1 (l.960), Definition 5.1 (l.975) | A, B(外側は b = L^64 を使う、Sec 7.1) | VERIFIED |  |
| Sec 5.1, Lemma 5.2 (l.993) | A, B | VERIFIED |  |
| Sec 5.1, Lemma 5.3 (l.1011) | A, B | VERIFIED |  |
| Sec 5.2 (l.1020–1055) 辺の分類、殻、窓 | A, B(外側は座標 J と K = 16 を使う、Sec 8.1) | GREEN | 未達 |
| Sec 5.2, Definition 5.4 (l.1056) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.5 (l.1061) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.6 (l.1074) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.7 (l.1084) | A, B | VERIFIED |  |
| Sec 5.3 (l.1109), Lemma 5.8 (l.1131) | A, B | VERIFIED |  |
| Sec 5.3, Lemma 5.9 (l.1152) | A, B | VERIFIED |  |
| Sec 5.4 (l.1182–1243) 組み立て | A, B | VERIFIED |  |
| Lemma 5.10 の証明、後処理 (l.1279–1293) | A, B | VERIFIED |  |
| Sec 5.4 l.1206–1243; Lemma 5.10 の証明 l.1265–1300(共有の核) | A(論文の規則)。ほかの規則を渡すときは B | VERIFIED |  |
| Sec 5.4, Algorithm 4 l.2–5 (l.1244, Sec 2 l.286–290) 基本の場合 | A, B | GREEN | 未達 |
| Sec 5.4, Algorithm 4 l.2 と l.6–12 + Lemma 5.10 (l.1265) | A, B | VERIFIED |  |
| Sec 5.4 l.1206–1221, Mode B (D-8) | B | VERIFIED |  |
| Sec 5.4, Mode B (D-11): 高さを厳密にした組み立て | B | VERIFIED |  |
| Alg 4 l.2–12, Mode B の入口 | B | GREEN | 未達：入口を呼ぶ性質テストが無い |
| Sec 5.5, Definition 5.11 (l.1303) | A, B | GREEN | 入力の検査のみ |
| Sec 5.5, Definition 5.12 (l.1308) | A, B | GREEN | 入力の検査のみ |
| Sec 5.5, Lemma 5.13 (l.1320) | A, B | VERIFIED |  |
| Sec 5.5, Lemma 5.14 (l.1342) | A, B | VERIFIED |  |
| Sec 5.5, Lemma 5.15 (l.1355) | A, B | VERIFIED |  |

#### Sec 6 ピボットの経路の証明書

テスト：単体、性質(Las Vegas)、差分。レビュー：`reviews/P4-REVIEW-owner-model.md`。

| 論文の項目 | Mode | Status | GREEN の理由、またはタスク |
|---|---|---|---|
| Sec 6, Definition 6.1 (l.1368) | A, B | VERIFIED |  |
| Sec 6.1 (l.1382–1392) 前処理と中央値による絞り込み | A, B | GREEN | 未達 |
| Sec 6.1, Algorithm 5 (l.1394) NameRoutes | A, B | VERIFIED |  |
| Sec 6.1 Algorithm 5, Sec 6.2 l.1491, Lemma 6.8: Mode B の入口 | B | VERIFIED |  |
| Sec 6.1, Lemma 6.2 (l.1424) | A | GREEN | 未達 |
| Sec 6.1, Lemma 6.3 (l.1439) | A | GREEN | 未達 |
| Sec 6.2, Algorithm 6 (l.1454) Estimate | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.4 (l.1509) | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.5 (l.1530) | A, B | GREEN | 未達 |
| Sec 6.2, Lemma 6.6 (l.1542) | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.7 (l.1560) | A, B | VERIFIED |  |
| Sec 6.3, Lemma 6.8 (l.1605) | A, B | GREEN | 未達(期待 O(M+N) の時間は未計測) |

#### Sec 7 持ち主のピボットへの補助の距離

テスト：単体、性質、差分。レビュー：`reviews/P4-REVIEW-owner-model.md`(オーバーフローの契約で FAIL、2.2)。

| 論文の項目 | Mode | Status | GREEN の理由、またはタスク |
|---|---|---|---|
| Sec 7.1 (l.1642–1652) 辺の分類 | A, B | VERIFIED |  |
| Sec 7.1, Lemma 7.1 (l.1653) | A, B | VERIFIED |  |
| Sec 7.2 (l.1662–1667), Lemma 7.2 (l.1668) | A, B | VERIFIED |  |
| Sec 7.3 (l.1692–1710) 断片、格子、カレンダー、原子 | A, B | VERIFIED | D-20 の範囲(レビュー F-1、7.1) |
| Sec 7.3, Lemma 7.3 (l.1711) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.4 (l.1736) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.5 (l.1751) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.6 (l.1762) | A, B | VERIFIED |  |
| Sec 7.4 (l.1780–1841) 族、run、原子の訪問 | A, B | VERIFIED |  |
| Sec 7.4, Algorithm 7 (l.1843) OwnerDistances | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.7 (l.1871) | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.8 (l.1919) | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.9 (l.1944) | A, B | VERIFIED |  |

#### Sec 8 外側の階層と単一始点のアルゴリズム

テスト：単体、性質、差分、結合、回帰。レビュー：`reviews/P4-REVIEW-outer.md`(公開の入口と基本の場合の経路は PASS。外側のパイプラインは範囲外)。

| 論文の項目 | Mode | Status | GREEN の理由、またはタスク |
|---|---|---|---|
| Sec 8.1 (l.1966–2001) 外側の状態グラフ | A, B | VERIFIED | D-32(P3-OUTER-DELETE-DOUBLE) |
| Sec 8.1, Lemma 8.1 (l.2002) | A, B | VERIFIED |  |
| Sec 8.1, Lemma 8.2 (l.2027) | A, B | VERIFIED |  |
| Sec 8.1, Lemma 8.3 (l.2053) | A, B | VERIFIED |  |
| Sec 8.2 (l.2076–2104) 数値の尺度と原子の置き換え | A | GREEN | 揃っていない入力を端から端まで確かめていない(Q-79、Open)。タスク：P4-SC14-UNALIGNED |
| Sec 8.2, Lemma 8.4 (l.2105) | A | GREEN | Sec 8.2 の行と同じ。タスク：P4-SC14-UNALIGNED |
| Sec 8.3, Algorithm 8 l.2 長さ 0 の辺の縮約 | A, B | GREEN | 未達(単体と差分のテスト) |
| Sec 8.3, Lemma 8.5 (l.2145) | A, B | GREEN | 未達(単体と差分のテスト) |
| Sec 8.3, Algorithm 8 l.4–7 基本の場合 (Sec 2 l.286–288, Lemma 3.2) | A | VERIFIED |  |
| Sec 8.3, Algorithm 8 l.4–7 基本の場合、二分ヒープ版 | A (D-1) | DEVIATES | 逸脱 D-1(ADR 0008)：走査の代わりに二分ヒープ |
| Sec 8.3, Algorithm 8 l.8–17 外側の構成 | A は直接呼んだときだけ(N < 2^64 では `paper_sssp` から到達しない、Q-04)。B は `PaperParams` で強制 | GREEN | 既知の誤り：D-20 がカレンダーの補助の量で例外を投げる(Q-85)。タスク：P3-CALENDAR-SCALE-OVERFLOW |
| Sec 8.3, Algorithm 8 l.2–7 (l.2167) ShortestPaths の入口 | A | VERIFIED (base branch only) |  |

## 3. 論文からの逸脱

説明、状態、関係する問いを含む一覧は `docs/PAPER_MAPPING.md` の 3 節にあります。今後の作業を縛る
決定は `docs/adr/` の ADR です。構造にかかわる逸脱の ADR は、今のところ
[ADR 0008](../adr/0008-mode-a-outer-base-case-variants.ja.md)(D-1)だけです。関連：
[ADR 0003](../adr/0003-three-implementation-modes.ja.md)(モード)、[ADR 0007](../adr/0007-no-fast-math.ja.md)。

| ID | 要約 | 状態 | 適用先 |
|---|---|---|---|
| D-1 | Alg 8 l.5 の基本の場合を、走査版の代わりに二分ヒープの Dijkstra で行う(`paper-faithful-d1`) | 採用(ADR 0008) | A |
| D-2 | 論文の対数の表の代わりに `std::bit_width` | 候補(ADR が必要)。使っていない | A, B |
| D-3 – D-6 | より簡単な構造(線分木の split–findmin、binary lifting の LCA/LA、巡回の始点の二分探索、Fibonacci ヒープの代わりの二分/4分ヒープ) | 候補。論文の経路ではどれも使っていない | A, B |
| D-7 – D-11, D-17 | Mode B の引数：閾値と区切りの大きさ、Sec 5.4 の定数、H、NameRoutes の再試行の上限と係数、高さを厳密にした組み立て | Mode B(D-8 と D-11 は実装済み。D-10 は要合意) | B |
| D-12 | −0.0 を +0.0 にそろえる | 候補(`Len::finite` で有効) | A, B |
| D-13 | 実数の多項式倍は、オーバーフローさせずに飽和させる | 採用(Q-38) | A, B |
| D-14, D-16 | テスト専用の切り替え(補いの申し出を切る、区画の大きさを明示する) | テスト専用 | テスト |
| D-15, D-19, D-22 | 和の符号つきの組を、1つの実数として作る | D-15、D-19 は候補。D-22 は採用 | A, B |
| D-18 | 区画の番号を整数の割り算で求める | P3-WORD-OPS で解消 | A, B |
| D-20, D-21 | uint64 のカレンダーの範囲の条件。Alg 7 を 2^7 倍した単位で動かす | 採用(D-20 はオーバーフローの規則と食い違う、Q-85) | A, B |
| D-23 – D-27 | 飽和、128 ビットで厳密な森の長さ、Sec 4 の double の拒否の規則 | 候補 | A, B |
| D-28 – D-30 | Sec 5.1 での同じ考え方(128 ビットの根からの距離、飽和した R_v、double の削除の判定) | D-30 は採用。D-28、D-29 は候補 | A, B |
| D-31 | 区画の MST の辺の分類を、断片の表の二分探索で求める | 候補 | A, B |
| D-32 | Sec 8.1 の削除の判定(l.1967)：右辺が無限大なら、w = +inf でも辺を残す | 採用(2026-11-30) | A, B |
| D-33 | [補足] `normalize` が弧とリンクの長さを検査し(有限、非負、リンク ≤ c0·h)、`std::invalid_argument` を投げる | 採用(2026-11-30) | A, B |
| D-34 | double では c0·h を2進の展開で作るので丸めが入る。c0 = 2^k または 3·2^k なら厳密で、今の呼び出し元はすべて c0 ≤ 2 | 採用(2026-11-30) | A, B |

「候補」は、`PAPER_MAPPING.md` に記録したが、ADR でまだ受け入れていないものです。有効な逸脱は、
そこの部品の表の Deviations の列に書いてあります。

## 4. 正しさの確かめ方

決まり：`CLAUDE.md`(正しさの決まり、TDD)、`.claude/skills/correctness-review/SKILL.md`。

- **差分テスト**(`tests/differential/`)。SSSP の実装を、それぞれ独立の oracle(Bellman–Ford、
  小さな階層では Floyd–Warshall、厳密な参照)と比べます。整数の重み：完全に一致。`double`：
  文書にした許容差(`Tolerance::for_path_hops`、`docs/design/numerics.md`)。通すために許容差を
  広げたことはありません。外側の構成は、Mode B で Bellman–Ford と基準の Dijkstra に対して比べます
  (`tests/differential/paper_experimental/test_outer_forced_vs_dijkstra.cpp`、PL-4–PL-11)。
- **`verify_sssp`**(`include/sssp/verify.hpp`、`src/verify/verify.cpp`)。最短経路木の検証：
  `dist[s] = 0`。どの弧も `dist[v] <= dist[u] + w` を満たす。木の弧はすべて等号で成り立つ。親を
  たどると `s` に着く。到達しない頂点は無限大。ベンチマークのすべての試行にも使います
  (`docs/design/benchmark_protocol.md` の 5 節)。
- **性質テスト**(`tests/property/`)。部品に使います。補題が述べる不変条件(たとえば Evaluate の
  I1–I8。P4-PROPERTY-EVAL で、種を固定し縮小つきのテストにもした。Lemma 4.7 の上界。Estimate の
  Las Vegas の振る舞い。カレンダーの性質。Lemma 8.1–8.3。P4-PROPERTY-OUTER で、Lemma 8.1 の振れ幅と、小さな入力すべてでの
  Lemma 8.3 の確認を加えた)。仕事量の上界は diagnostics を有効にして
  数えます。ここでは実行時間を計りません。
- **回帰テスト**(`tests/regression/`)。最小にした反例は、修正の前に、`tests/regression/cases/` の
  記録とともに加えます(たとえば `20261127-outer-delete-double`、`20261127-normalize-invalid-lengths`、
  `20261127-evaluate-range-copies`)。
- **Sanitizer。** `make sanitizer`(preset `sanitizer`)と、GitHub Actions の `sanitizer` の
  workflow。P4-SANITIZER：`main` の b9a3f76 での sanitizer 45979821739 は、Mode B で外側を強制する
  テストを含む全テストで成功しました。`main` の 8133b84(09d7e58、2d65d96、d0bd0cf を含む)では、
  ci 46333107912 と sanitizer 46333107955 が成功しました。7214201 では、push の ci 46338916012 が
  成功しました。sanitizer の証跡はブランチの 46333261653 です(push の sanitizer は、後の push で取り消され
  ました)。6a54f66(e031252 を含む)の push の CI は、まだ実行中です。
- **独立のレビュー。** コードを書いていない正しさのレビュー担当による4件のレビュー
  (`docs/reviews/`、判定は 2.2)。まだ独立にレビューしていないもの：外側のパイプライン
  (Alg 8 l.8–17)、Sec 8.2 の組み立て、Mode B の差分の確認の全体(P4-REVIEW と P4-DIFF-MODE-B は
  TODO)。レビューの fuzz の件数は各報告にあり、ここでは繰り返しません。
- **オーバーフローの契約**(`include/sssp/paper.hpp`、uint64 の重み)。結果は厳密であるか、呼び出しが
  例外を投げるかのどちらかです。誤った値は返しません。
  - **Q-81**(決定済み)：Estimate の標本の探索で、経路の長さ d + w が 2^64 に達すると
    `std::overflow_error` を投げます。実際の経路の長さなので、契約はこれを許します。
    P3-ESTIMATE-RADIUS-DOUBLE のテストで固定しました。
  - **Q-83、Q-84**(決定済み)：契約の d[u] + w は、その頂点そのものへの仮の経路の長さです。状態の
    複製の制約つきの距離は補助の量です。`overflow_error` を投げるのは、どの複製にも値が無い頂点だけ
    です。P3-EVAL-RANGE-COPIES で実装し、e031252 で `main` に入りました(回帰の例
    `20261127-evaluate-range-copies`)。
  - **Q-85**(決定済み)：D-20 のカレンダーの量は補助の量で、例外を投げてはいけません。実装
    (P3-CALENDAR-SCALE-OVERFLOW)はまだ `main` にありません。
- **fast-math を使わない。** `cmake/Warnings.cmake` が `-fno-fast-math` を強制します(ADR 0007)。

## 5. fallback の扱い

決まり(`CLAUDE.md`)：Mode A または B が、論文の構成の代わりに直接の探索で領域を扱うときは、
必ず `FallbackRecord{reason, vertices, edges}` を積みます。黙って fallback するのは不具合です。

- **Mode A、外側。** 外側の閾値 N > L_N^64(Sec 2 l.286、Alg 8 l.4)が初めて成り立つのは
  N = 589^64 + 1 で、N < 2^64 のどの N でも成り立ちません。そのため `paper_sssp` の呼び出しは
  すべて基本の場合(Alg 8 l.4–7)に進み、縮約した後の大きさ (N, m') で `FallbackRecord` をちょうど
  1つ残します。理由の文字列は、`paper-faithful` では
  `outer: N <= L_N^64 (paper base case, scan Dijkstra)`、`paper-faithful-d1` では
  `outer: N <= L_N^64 (paper base case, binary-heap Dijkstra, deviation D-1)` です。これは論文自身の
  基本の場合で、正当です。ただし、**`paper-faithful` で計った時間は、長さ 0 の辺の縮約、基本の場合の
  Dijkstra、復元の時間であり、論文の外側の構成の時間ではありません。** 外側の構成は論文の定数で
  組み込まれていますが(Q-04)、この大きさでは到達しません。
- **Mode A、局所。** 局所の閾値 k > 2·L_k^4(Alg 4 l.2)が初めて成り立つのは k = 209,953 です。
  それより小さい場合は局所の基本の場合に進み、`local: k <= 2*L_k^4 (paper base case)` を残します。
  Mode A では外側の構成に到達しないので、これが起きるのは局所の部品を直接呼んだときだけです。
- **Mode B。** 外側の分岐は、部品が残す記録だけを残します：各原子の Alg 4 の基本の場合と、再試行の
  上限に達したときの NameRoutes の D-10 の記録です。引数の選び方は fallback ではありません。
  `params.*` のカウンタとして記録します(`SSSP_DIAGNOSTICS=0` でも)。扱えない引数の組は
  `std::invalid_argument` を投げ、構成の例外はそのまま呼び出し元に届きます。ほかの探索で置き換え
  ません。ピボットが1つの実行(t = 1)は論文の構成であり、fallback ではありません(Q-72)。
- **Mode C。** `practical-local` は、縮約した後の始点の成分が1頂点のときと、縮約した後の頂点数が
  `direct_search_max_vertices`(既定は 16)以下のときに、fallback を記録します。
- **割合の示し方(Q-69)。** 理由ごとに、(`vertices` の和) / N と (`edges` の和) / m を並べて示し、
  理由をまたいだ合計は出しません(1つの頂点が複数の原子に入りうるため)。代表の値は、局所の基本の
  場合(Alg 4)の理由の割合です。**時間は必ず fallback の割合と一緒に、隣の列に示します。**
- **分母は決まっていません(Q-82、Open)。** 記録は縮約した後の (N, m') を持ちますが、
  `scripts/analyze_results.py` は元の n と m で割ります。そのため、長さ 0 の辺や到達しない部分が
  多い入力では、どの部分も外側の構成を動かしていないのに、割合が 1 よりずっと小さく出ます。
  修正は P6-FALLBACK-SHARE-DENOM(TODO)です。それまでは、表に縮約した後と元の両方の大きさを載せ、
  入力をまたいで割合を比べません。

## 6. 計測

### 6.1 方法

手順の全体は `docs/design/benchmark_protocol.md` にあります(スキーマは
`docs/design/benchmark_schema.md`、runner は `docs/design/benchmark_runner_cli.md`)。要約：

- preset は `release` だけ(`SSSP_DIAGNOSTICS=OFF`)。カウンタは別の `release-diag` の実行から取り、
  時間とは混ぜません。
- どのアルゴリズムにも、同じ `CsrGraph`、同じ始点(種から選ぶ)、同じ warm-up と繰り返し。仕事の
  順番は固定の種で並べ替え。1つの仕事に1つのプロセス(最大 RSS のため)。
- 時間は preprocess / sssp / tree / end-to-end に分けます。グラフの生成と入出力は含めません。
- warm-up：1(標準)、2(full)。繰り返し：開発では 5、公表する数値では 20 以上。
- すべての試行を検証します(`verify_sssp`)。検証に落ちた試行は捨てずに、失敗として記録します。
- 統計：中央値、平均、p95、標準偏差、n。
- 機械の条件(AC 電源、温度の確認、前後の負荷の記録)と環境のメタデータを結果の隣に保存します：
  protocol の 7 節と `benchmark` の skill。
- この報告書の数値には、GitHub がホストする runner を使いません。
- `main` の runner に登録されたアルゴリズム：`dijkstra-binary`、`dijkstra-4ary`、
  `dijkstra-fibonacci`、`dijkstra-radix`(uint64 のみ)、`bellman-ford`(oracle)、`paper-faithful`、
  `paper-faithful-d1`、`practical-local`(uint64 のみ)。`paper-experimental`(Mode B)、`paper`、
  `paper-optimized` は予約名で、登録されていません。そのため、外側の構成はまだベンチマークの runner
  では動かせません。

### 6.2 結果(枠のみ)

環境(機械、OS、コンパイラ、git の SHA、実行の id)：`not measured`。

時間はナノ秒で、n 回の試行の中央値 [p95]。`not measured`(未計測)のセルは、タスク
P6-BENCH-STANDARD(当てはめは P6-SCALING)を待っています。`not applicable` は該当なしです。

| グラフの種類 / 重み | n | m | アルゴリズム | 試行の回数 | 中央値 | 平均 | p95 | 標準偏差 | fallback の割合、縮約後 (N/m') | fallback の割合、元 (N/n, m'/m) |
|---|---|---|---|---|---|---|---|---|---|---|
| not measured | not measured | not measured | `dijkstra-binary` | not measured | not measured | not measured | not measured | not measured | not applicable | not applicable |
| not measured | not measured | not measured | `paper-faithful` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `paper-faithful-d1` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `paper-experimental` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `practical-local` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |

`paper-experimental` の行は、その名前が runner に登録されるまで `not measured` のままです。

最大 RSS：`not measured`。

規模の当てはめ(タスク P6-SCALING、道具 `scripts/scaling_fit.py`、`make scaling`)：少なくとも
2 桁にわたる 4 つ以上の大きさ。当てはめた指数と、操作の回数と m + n log log log n との比較：
`not measured`。`paper-faithful` での当てはめは、論文の上界ではなく、基本の場合(走査版か
ヒープ版の Dijkstra)を表します。そうした結果には、必ずこのことを並べて書きます。

`dijkstra-binary` に対する速さの比：`not measured`。

この下書きでは、論文のアルゴリズムの速さについて何も述べません。

## 7. 既知の制約と未解決の問い

### 7.1 制約

今の `main` の事実：

- 主張された O(m + n log log log n) は**再現しておらず**、計ってもいません。論文の定数では、
  現実的な入力で外側の構成は動きません。動くのは Mode B だけで、そこでは D-7 が閾値を下げ、
  線形の主張は成り立たなくなります。
- GREEN の行を残している既知の誤りは 2.3 にあります。誤った値が知られているのは、Sec 4 の `double`
  だけです(F-1、反例 2)。uint64 の誤りは、正しい入力での例外です(F-4、D-20)。
- uint64 の範囲：Sec 7.3 のカレンダーは、十分条件として 2^10·max R < 2^64 を要します(D-20)。
  それより大きい入力は、距離が収まっていても `std::overflow_error` を出すことがあります(Q-85。
  P3-CALENDAR-SCALE-OVERFLOW と P3-WIDE-SCALED-KEYS は `main` に無い)。
- double の範囲：正しさを確かめたのは整数と2進の有限小数(dyadic)の重みだけです(Q-55 の案 A、
  Q-63)。dyadic でない double は、外側の構成でほとんどが拒まれます(Q-87：実装担当の報告では、
  140 回のうち 78 回が Lemma 8.5 の等号の確認で拒まれた)。
- Sec 8.2 の揃っていない区画は、端から端まで動かしていません(Q-79、P4-SC14-UNALIGNED)。
- Mode B：外側の分岐は D-8、D-11、D-9 を扱えません(Q-88)。Mode B の差分の確認の全体
  (P4-DIFF-MODE-B)と網羅率の報告(P4-COVERAGE)は TODO です。
- `practical-local` は uint64 だけで登録されています。

### 7.2 未解決の問い

`main` の `docs/research/open-questions.md` から。

| ID | 内容 | 状態 |
|---|---|---|
| Q-79 | Sec 8.2 の揃っていない区画を端から端まで動かせない(uint64 も double も止まる) | Open(P4-SC14-UNALIGNED) |
| Q-81 | Estimate の標本の探索：d + w が 2^64 に達すると例外 | 決定：許す(経路の長さ) |
| Q-82 | fallback の割合の分母 | Open(P6-FALLBACK-SHARE-DENOM) |
| Q-83 | オーバーフローの規則の d[u] + w は、状態の複製の制約つきの距離を含むか | 決定：含まない(P3-EVAL-RANGE-COPIES で実装、e031252) |
| Q-84 | 複製の最小をとるときに、値の無い頂点をどう扱うか | 決定 |
| Q-85 | D-20 のカレンダーの量は経路の長さか、補助の量か | 決定：補助の量で、例外を投げない(実装は `main` に無い) |
| Q-86 | 数値による Lemma 7.9 の違反を `std::logic_error` とするか `std::domain_error` とするか | Open |
| Q-87 | Mode B の double の範囲を文書に書くか | Open |
| Q-88 | Mode B が NameRoutes で t = 1 に固定しているので、外側の分岐で D-9 を使えない | Open |
| Q-89 | Sec 8.1 に、ライブラリ側の検査器 `check_outer_states` が無い | Open |
| Q-90 | 受け付ける c0 に上限を設けるか(c0 = 2^30 で Evaluate が返らない) | Open |
| Q-91 | `evaluate_normalized` と `PortionedEvaluator` が、手で作った `NormalizedHierarchy` を検査しない | Open |
| Q-92 | 原子の大きさと外側の b。論文から導けること：どの原子も頂点は b 個より少なく(Sec 7.3 l.1708、Lemma 7.5)、Alg 4 の radial の分岐には N ≥ 32 が要る(Sec 5.4 l.1206)。よって radial の原子には外側の b ≥ 33 が要る。b ≥ 64 で radial の原子が出る回数は、論文からは予測できない。出どころ：P5-EXP-THRESHOLDS(閾値を下げた Mode B。`main` の 7214201)での観察 | Open |
| Q-05 | 整数の対数の表か `bit_width` か(D-2) | 要合意 |
| Q-43 | Estimate の多語の整数 H と j | 要合意 |
| Q-45 | Mode B での NameRoutes の上限(D-10) | 要合意 |
| Q-50 | 正規化の後の縮約したノードの高さ | 要合意 |

### 7.3 未統合の作業(結果ではない)

次のタスクには、`wip/*` のブランチの上に、`main` に無い作業があります(`docs/PROGRESS.md` の
「Resume here」)。どれもこの報告書の結果ではありません。状態だけを載せます。

| タスク | ブランチ | 状態 |
|---|---|---|
| P3-EVAL-ORIGIN-SATURATION | `wip/p3-eval-origin-saturation` | 修正はコミット済み。証跡は GREEN まで(REFACTOR と done が無い)。CI を起動済み |
| P3-CALENDAR-SCALE-OVERFLOW | `wip/p3-calendar-scale-overflow` | 修正とテストを WIP としてコミット済み。証跡には RED があり、GREEN が無い。CI を起動済み |
| P3-EVAL-DOUBLE-ROUNDING | `wip/handoff`(下書きのみ) | 未着手(TODO) |
| P4-COVERAGE | `wip/coverage-main` | 網羅率の workflow(手動起動のみ)をコミット済み。TDD の証跡は無い(TODO) |

## 8. 再現の手順

前提：C++20 のコンパイラ、CMake、Ninja、`uv`。論文は手元に取得します(コミットしません)。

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

ベンチマークの実行は、`docs/design/benchmark_protocol.md` の 7 節の条件(機械が空いている、AC 電源、
温度による制限が無い)のもとでだけ有効です。実行の id と、計ったビルドのコミットの SHA を結果に
添えます。
