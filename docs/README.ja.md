# 文書の案内

[English](README.md) | **日本語** | [简体中文](README.zh-CN.md)

## P8の追加調査（2026-12-03）

P8の修正と有限範囲のモデル・入力契約の検証は[限定した結果報告](reports/p8-results.ja.md)にまとめた。事前登録した本実験と最終CI/sanitizerはGitHub Actionsで成功し、本実験480プロセスは全件完了、失敗・欠落0件だった。受理済み予備実験と100万頂点の失敗4件は別に保持する。一般実数の正しさ、停止性、実装全体の期待計算量の義務は未解決で、論文の完全再現は確立していない。 既存の行カバレッジ95.15%は以前のスナップショットの値で、P8で再計測していない。

このページでは、`docs/` の下に何があり、それぞれ誰のためのもので、どの順に読むとよいかを説明します。プロジェクトの概要は[トップの README](../README.ja.md) を見てください。

ほとんどの文書は、英語(`<name>.md`)、日本語(`<name>.ja.md`)、簡体字中国語(`<name>.zh-CN.md`)の 3 つの版が同じ場所に並んでいます。英語版しかない文書は [言語](#言語) の節にまとめています。ファイル名、節の番号、コマンド、識別子はどの言語でも同じです。

## どこから読むか

| やりたいこと | 読む順番 |
|---|---|
| ここまでに何が分かったかを知る | [../README.ja.md](../README.ja.md) → [research/thresholds.ja.md](research/thresholds.ja.md) §2–§3 → [ADR 0003](adr/0003-three-implementation-modes.ja.md) → [ADR 0008](adr/0008-mode-a-outer-base-case-variants.ja.md) |
| 何を再現し、どこまで確かめたかを知る | [PAPER_MAPPING.ja.md](PAPER_MAPPING.ja.md) → [reviews/](reviews/) → [reports/reproduction.ja.md](reports/reproduction.ja.md) |
| 何が終わり、次に何をするかを知る | [PROGRESS.md](PROGRESS.md) → [TASKS.md](TASKS.md) |
| 論文の一部を実装する | [research/README.ja.md](research/README.ja.md) → 担当する節のノート → [PAPER_MAPPING.ja.md](PAPER_MAPPING.ja.md) → [research/open-questions.ja.md](research/open-questions.ja.md) → [tdd/README.md](tdd/README.md) |
| グラフ、ベースライン、検証に手を入れる | [design/graph_library.ja.md](design/graph_library.ja.md)、[design/baselines.ja.md](design/baselines.ja.md)、[design/numerics.ja.md](design/numerics.ja.md) |
| ベンチマークを実行する・確かめる | [design/benchmark_protocol.ja.md](design/benchmark_protocol.ja.md) → [design/benchmark_schema.ja.md](design/benchmark_schema.ja.md) → [design/benchmark_runner_cli.ja.md](design/benchmark_runner_cli.ja.md) → [research/prior_work_and_oss.ja.md](research/prior_work_and_oss.ja.md) |
| CI やツールを変える | [design/ci.ja.md](design/ci.ja.md)、[design/harness.ja.md](design/harness.ja.md)、続けてそこから参照されている ADR |
| コードで貢献する | [../CONTRIBUTING.ja.md](../CONTRIBUTING.ja.md) → [tdd/README.md](tdd/README.md) → [TASKS.md](TASKS.md) |

## それぞれの中身

### `research/` — 論文を読む

論文(arXiv 2611.34911v1)を節ごとに、自分たちの言葉で解説したノートです。定義、補題、アルゴリズム、定数、それらの依存関係、実装で気をつけるべき点を書いています。論文そのものはリポジトリに置いていません。手元で読むには `make fetch-paper` を実行します。`l.284` のような行番号は、このスクリプトが取り出したテキストの行番号です。

- **読む人:** 論文の構成要素を実装・レビューする人。論文についての私たちの主張を確かめたい人。
- **索引と読む順番:** [research/README.ja.md](research/README.ja.md)。
- **最も重要なノート:** [research/thresholds.ja.md](research/thresholds.ja.md)。論文の構成が動き始める正確なサイズと、どの定数が正しさに効き、どの定数が実行時間だけに効くか。
- **先行研究:** [research/prior_work_and_oss.ja.md](research/prior_work_and_oss.ja.md)。関連するアルゴリズムと、既存のオープンソース実装(ライセンスつき)。

| ノート | 範囲 | ほかの言語 |
|---|---|---|
| [01_preliminaries_primitives.ja.md](research/01_preliminaries_primitives.ja.md) | Sec 1–3 | [English](research/01_preliminaries_primitives.md) · [简体中文](research/01_preliminaries_primitives.zh-CN.md) |
| [02_ordered_hierarchy_local.ja.md](research/02_ordered_hierarchy_local.ja.md) | Sec 4–5 | [English](research/02_ordered_hierarchy_local.md) · [简体中文](research/02_ordered_hierarchy_local.zh-CN.md) |
| [03_pivots_aux_outer.ja.md](research/03_pivots_aux_outer.ja.md) | Sec 6–8 | [English](research/03_pivots_aux_outer.md) · [简体中文](research/03_pivots_aux_outer.zh-CN.md) |
| [04_outer_scales_pipeline.ja.md](research/04_outer_scales_pipeline.ja.md) | Sec 8.2–8.3 | [English](research/04_outer_scales_pipeline.md) · [简体中文](research/04_outer_scales_pipeline.zh-CN.md) |
| [thresholds.ja.md](research/thresholds.ja.md) | 閾値と定数 | [English](research/thresholds.md) · [简体中文](research/thresholds.zh-CN.md) |
| [prior_work_and_oss.ja.md](research/prior_work_and_oss.ja.md) | 先行研究と既存の OSS | [English](research/prior_work_and_oss.md) · [简体中文](research/prior_work_and_oss.zh-CN.md) |
| [open-questions.ja.md](research/open-questions.ja.md) | 論文全体のあいまいな点(`Q-<n>`) | [English](research/open-questions.md) · [简体中文](research/open-questions.zh-CN.md) |

### `PAPER_MAPPING.md` — 論文とコードの対応

論文の定義・補題・アルゴリズム・主要な定数ごとに 1 行ずつ、実装するモジュール、テスト、モード(A か B)、状態(TODO、RED、GREEN、VERIFIED、DEVIATES)を書いた表です。論文からの**逸脱**(`D-<n>`)もすべてここに載せます。`src/paper/` や `src/experimental/paper_experimental/` に手を入れる前に読み、そこを変えるたびに更新します。日本語版は [PAPER_MAPPING.ja.md](PAPER_MAPPING.ja.md) です。

### `design/` — コードの作り

論文から取ったものではない部分の設計文書です。

| 文書 | 内容 | ほかの言語 |
|---|---|---|
| [graph_library.ja.md](design/graph_library.ja.md) | グラフの表現、テキスト形式、再現可能な生成器、`sssp_gen` | [English](design/graph_library.md) · [简体中文](design/graph_library.zh-CN.md) |
| [baselines.ja.md](design/baselines.ja.md) | Dijkstra の各版とヒープ、同点の扱い、演算のカウンタ | [English](design/baselines.md) · [简体中文](design/baselines.zh-CN.md) |
| [numerics.ja.md](design/numerics.ja.md) | 比較・加算モデルと IEEE-754 の `double` の違い。`double` の結果に使う許容誤差とその根拠 | [English](design/numerics.md) · [简体中文](design/numerics.zh-CN.md) |
| [benchmark_protocol.ja.md](design/benchmark_protocol.ja.md) | ベンチマークの実行方法: ビルド、反復、計時の範囲、検証、統計、計測の組 | [English](design/benchmark_protocol.md) · [简体中文](design/benchmark_protocol.zh-CN.md) |
| [benchmark_schema.ja.md](design/benchmark_schema.ja.md) | ベンチマーク結果のレコードの形式 | [English](design/benchmark_schema.md) · [简体中文](design/benchmark_schema.zh-CN.md) |
| [benchmark_runner_cli.ja.md](design/benchmark_runner_cli.ja.md) | C++ のベンチマーク用ランナーのコマンドライン | [English](design/benchmark_runner_cli.md) · [简体中文](design/benchmark_runner_cli.zh-CN.md) |
| [ci.ja.md](design/ci.ja.md) | GitHub Actions のワークフロー(shard への分割を含む)と、環境構築のスクリプト | [English](design/ci.md) · [简体中文](design/ci.zh-CN.md) |
| [harness.ja.md](design/harness.ja.md) | 開発の仕組み: Claude Code の hook と `scripts/tdd.py` | [English](design/harness.md) · [简体中文](design/harness.zh-CN.md) |

- **読む人:** その部分を変える貢献者と、レビューする人。

### `adr/` — 決定の記録

Architecture Decision Record(設計上の決定の記録)です。今後の作業を縛る決定ごとに短いファイルを 1 つ作り、背景と帰結を書きます。決定は消さずに、新しい ADR で置き換えます。索引は [adr/README.ja.md](adr/README.ja.md)([English](adr/README.md) · [简体中文](adr/README.zh-CN.md))です。どの ADR にも、同じ場所に `.ja.md` と `.zh-CN.md` の版があります。まず [0003](adr/0003-three-implementation-modes.ja.md)(3 つのモード)と [0008](adr/0008-mode-a-outer-base-case-variants.ja.md)(論文に忠実な基本ケース)を読んでください。

- **読む人:** 変更を提案する前に「なぜこうなっているのか」を知りたい人。

### `reviews/` — 独立した正しさのレビュー

レビューするコードを書いていない担当による報告です。それぞれ、モード A の構成要素のまとまりを、レビューのために書いた参照実装と照らして崩そうとし、項目ごとに判定を記録します。見つかった誤りは [TASKS.md](TASKS.md) のタスクになります。

| 報告 | 範囲 | 全体の判定 |
|---|---|---|
| [P4-REVIEW-hierarchy.md](reviews/P4-REVIEW-hierarchy.md) | Sec 4: 順序付き階層とその評価 | FAIL(`double` で誤った距離、`uint64_t` の origin の規則。修正中) |
| [P4-REVIEW-local.md](reviews/P4-REVIEW-local.md) | Sec 5: 局所階層 | FAIL(正しい入力で、2^62 付近の重みで `overflow_error`) |
| [P4-REVIEW-owner-model.md](reviews/P4-REVIEW-owner-model.md) | Sec 2–3 と 6–7: 計算モデル、基本部品、ピボット、owner 距離 | FAIL(オーバーフローの約束に 1 件違反。誤った値は見つからず) |
| [P4-REVIEW-outer.md](reviews/P4-REVIEW-outer.md) | Sec 8 の構成要素と公開の入口 | 公開の入口と基本ケースの経路について PASS |

- **読む人:** 実装をどこまで信用できるかを知りたい人。
- レビューは、各報告に書いた特定のコミットで行いました。その後の修正は [TASKS.md](TASKS.md) で追っています。

### `TASKS.md` と `PROGRESS.md` — 進捗の管理

- [TASKS.md](TASKS.md) は作業項目の唯一の一覧です。ID、優先度、状態、依存関係、受け入れ条件、テストの証跡、完了したコミットを書きます。
- [PROGRESS.md](PROGRESS.md) は短い現況です。いまの段階、CI の状態、作業途中のブランチ、既知の問題、次のタスクを書きます。作業を再開するときに最初に読みます。

どちらも取りまとめ役のメンテナが管理します。ほかの貢献者は、並行して直接編集せずに、変更を提案してください。

### `tdd/` と `TDD_LOG.md` — テストを先に書いた証跡

機能の追加やバグの修正には、それぞれタスクのファイル `tdd/tasks/<ID>.json` があります。失敗したテストの実行(RED)、通った実行(GREEN)、リファクタリング後の実行を、コマンド、終了コード、出力とともに記録します。形式は [tdd/README.md](tdd/README.md) にあります。`TDD_LOG.md` はこれらのファイルから `scripts/tdd.py log` で生成するログで、手で編集しません。

- **読む人:** 変更が本当にテストを先に書いて作られたかを確かめるレビュー担当。

### `reports/` — 結果

[reports/reproduction.ja.md](reports/reproduction.ja.md) は現時点の完成した再現報告で、再現範囲、逸脱、レビューの判定、実測の研究を記します。
現在の評価を先に置き、過去の草稿は明示的に保存しています。過去の未完了状態は現在の状態ではありません。
標準スイートは32条件の収集と再監査が完了しました。計画・試行・終了は3456プロセス、完了3130件、失敗326件（6000MiB仮想アドレス空間上限下のexit 5割り当て失敗262件、exit 124のプロセスtimeout 64件）で、部分完了・中断・未記録はすべて0件です。明示的なサイズ除外64件は別に扱います。元の[Actions run 46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109)はhosted runnerの通信断でreport集計に失敗しました。原因は未特定で、report成果物は生成されていません。同じ元の32成果物を使った解析専用[46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251)が`de5ef23`で成功し、同一ソースの通常CIとsanitizerも成功しました。[完全な解析パッケージ](../results/summary/standard/analysis/README.ja.md)に計算済みCSV全7件、出典、確認済みの図を保存しています。
[reports/scaling.ja.md](reports/scaling.ja.md) は対象条件、実行件数の照合、当てはめ条件を、
[reports/correctness-review.ja.md](reports/correctness-review.ja.md) は修正、一意行カバレッジ 95.15% の受理結果、残るレビューの制約を記します。[スコープ付き独立 AGENT レビュー](reviews/P4-REVIEW-outer-mode-b-20261202.md)は有限の外側・モード B・D-35/D-36範囲で PASS となり、CI と sanitizer の全ゲートも成功しました。人間のレビューや全入力の証明ではありません。
実測値はすべて保存した実行を根拠にする必要があります。

## 言語

| 文書 | English | 日本語 | 简体中文 |
|---|---|---|---|
| トップの README | [README.md](../README.md) | [README.ja.md](../README.ja.md) | [README.zh-CN.md](../README.zh-CN.md) |
| この案内 | [README.md](README.md) | [README.ja.md](README.ja.md) | [README.zh-CN.md](README.zh-CN.md) |
| 貢献の手引き | [CONTRIBUTING.md](../CONTRIBUTING.md) | [CONTRIBUTING.ja.md](../CONTRIBUTING.ja.md) | [CONTRIBUTING.zh-CN.md](../CONTRIBUTING.zh-CN.md) |
| 研究ノート(索引) | [research/README.md](research/README.md) | [research/README.ja.md](research/README.ja.md) | [research/README.zh-CN.md](research/README.zh-CN.md) |
| 論文とコードの対応表 | [PAPER_MAPPING.md](PAPER_MAPPING.md) | [PAPER_MAPPING.ja.md](PAPER_MAPPING.ja.md) | まだ無い |
| 決定の記録(索引) | [adr/README.md](adr/README.md) | [adr/README.ja.md](adr/README.ja.md) | [adr/README.zh-CN.md](adr/README.zh-CN.md) |
| 設計文書 | [design/](design/) | 上の表を参照 | 上の表を参照 |
| 再現報告 | [reports/reproduction.md](reports/reproduction.md) | [reports/reproduction.ja.md](reports/reproduction.ja.md) | [reports/reproduction.zh-CN.md](reports/reproduction.zh-CN.md) |
| 正しさの根拠 | [reports/correctness-review.md](reports/correctness-review.md) | [reports/correctness-review.ja.md](reports/correctness-review.ja.md) | [reports/correctness-review.zh-CN.md](reports/correctness-review.zh-CN.md) |
| スケーリング研究 | [reports/scaling.md](reports/scaling.md) | [reports/scaling.ja.md](reports/scaling.ja.md) | [reports/scaling.zh-CN.md](reports/scaling.zh-CN.md) |
| 元のレビュー、`TASKS.md`、`PROGRESS.md`、`TDD_LOG.md`、`tdd/README.md` | 英語版のみ | — | — |

## 決まりごと

- 論文は節・補題・アルゴリズム・行番号で参照し、長く引用しません。
- 計測した数値と推定した数値を混ぜません。計測していないものは「未計測」(not measured)と書きます。
- 絶対パスや個人の情報を書きません(公開リポジトリのため)。変更を公開する前に `make public-safety` を実行します。
