# almost-linear-sssp

[English](README.md) | **日本語** | [简体中文](README.zh-CN.md)

## 研究用プレリリース（2026-12-03）

[v0.1.0-rc.1](https://github.com/ayutaz/almost-linear-sssp/releases/tag/v0.1.0-rc.1)を公開した。Linux x86_64・macOS arm64のツールを検証済み。[リリース検証記録](docs/releases/v0.1.0-rc.1-validation.json)に正確なソース、CI/sanitizer、配布物ハッシュ、認証なしの公開ダウンロード確認を保持する。論文の完全再現に関する未解決点は残る。詳細はリリースノートとP8報告を参照。

## P8の追加調査（2026-12-03）

P8の修正と有限範囲のモデル・入力契約の検証は[限定した結果報告](docs/reports/p8-results.ja.md)にまとめた。事前登録した本実験と最終CI/sanitizerはGitHub Actionsで成功し、本実験480プロセスは全件完了、失敗・欠落0件だった。受理済み予備実験と100万頂点の失敗4件は別に保持する。一般実数の正しさ、停止性、実装全体の期待計算量の義務は未解決で、論文の完全再現は確立していない。 既存の行カバレッジ95.15%は以前のスナップショットの値で、P8で再計測していない。

Iman Gholami と MohammadTaghi Hajiaghayi の論文 **「Linear Single-Source Shortest Path, Almost」**
([arXiv:2611.34911v1](https://arxiv.org/abs/2611.34911))を、独立に再現・検証し、性能を測るプロジェクトです。

論文のアルゴリズムを C++20 で実装し、結果を独立した参照実装で確かめ、受理した実行を Dijkstra 法と比較します。著者とは関係のない、独立したプロジェクトです。

> **状態: 正しさの修正、範囲を限定したレビュー、標準計測の解析を完了しました。**
> 外側の構成を含む Sec 2〜8 を実装済みです。修正後のソースは Linux CI と sanitizer を通過し、
> `src/paper` の一意な実行可能行のカバレッジは 10268/10791(95.15%)です。
> 標準32条件の計測・解析を完了し、失敗プロセスと当てはめ拒否を残し、探索的な結果をレポートとCSVに記録しました。
> 修正後の外側の構成・モード B の独立エージェントレビューは、範囲を限定したPASSを記録し、全体CI/sanitizerも成功しました。

## 目次

- [現状](#現状)
- [論文の要旨](#論文の要旨)
- [閾値がなぜ重要か](#閾値がなぜ重要か)
- [はじめかた](#はじめかた)
- [アルゴリズム](#アルゴリズム)
- [正しさの確かめかた](#正しさの確かめかた)
- [ベンチマーク](#ベンチマーク)
- [リポジトリの構成](#リポジトリの構成)
- [文書](#文書)
- [関連研究](#関連研究)
- [引用](#引用)
- [ライセンス](#ライセンス)
- [免責](#免責)

## 現状

2026-12-02 時点のローカル統合状態です。下記の SHA は検証対象を示します。
リモートの `main` にすべてのローカル変更が含まれることを意味しません。

| 項目 | 状態 |
|---|---|
| グラフのライブラリ: CSR、隣接リスト、辺リスト。辺リスト形式と DIMACS `.gr` の入出力 | 完了 |
| 再現可能なグラフ生成器と、コマンドラインツール `sssp_gen` | 完了 |
| ベースライン: Bellman–Ford。二分ヒープ、4-ary ヒープ、Fibonacci ヒープ、radix ヒープの Dijkstra | 完了 |
| 検証: 最短路木の検証器、厳密な有理数の参照実装、演算回数を数える `Counted<W>` | 完了 |
| 差分テストの仕組み、ベンチマークのランナー(`sssp_bench_runner`、`sssp_bench`)、スケーリングの当てはめの道具 | 完了 |
| モード A(論文に忠実)、Sec 2〜8。外側の構成(Algorithm 8 l.8–17)を含む | 実装済み |
| モード A の構成要素の検証 | origin/calendar、double-gap、wide-key の計画した修正を統合済み。検証範囲と残る制約は [correctness-review](docs/reports/correctness-review.ja.md) を参照 |
| モード A の構成要素の、独立した正しさのレビュー | [docs/reviews/](docs/reviews/)に過去の4本の報告。修正後の指摘状況を照合済み。[修正後の独立エージェントレビュー](docs/reviews/P4-REVIEW-outer-mode-b-20261202.md)は`eb0ae58`の外側・モード B・D-35/D-36に範囲を限定したPASS。全体CI/sanitizerも成功 |
| モード B(論文の実験版): 閾値を設定で変えられる | 名前付き Q-03 設定 4 組を登録済み。差分テストは生成器 10 系列すべて、solver seed 20 個以上を含む。SC-14 では実際に未整列ブロックを含む入力 300 個を確認 |
| モード C(実用最適化) | 最初の版: `practical-local`([アルゴリズム](#アルゴリズム)を参照) |
| CI(GitHub Actions の `ci` と `sanitizer`。shard に分けて実行) | 計測ソース`2cf8ceb`・カバレッジ修正`68277c2`・レビューソース`eb0ae58`で両方成功。アルゴリズム・build入力は同一 |
| 論文部分の実行可能行カバレッジ | 10268/10791(95.15%)。未実行 523 行も分母に保持。[集計と来歴](results/summary/paper_line_coverage_provenance.json) |
| ベンチマークの結果 | 標準計測[46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109)：3456件を試行・終了、完了3130件、失敗326件。解析専用[46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251)が成功。[結果と当てはめ拒否](docs/reports/scaling.ja.md) |

作業項目の一覧は [docs/TASKS.md](docs/TASKS.md)、現在の要約は [docs/PROGRESS.md](docs/PROGRESS.md) にあります。論文の項目ごとの状態は [docs/PAPER_MAPPING.ja.md](docs/PAPER_MAPPING.ja.md) にあります。

## 論文の要旨

`n` 頂点・`m` 辺で、辺の長さが非負の実数の無向グラフが与えられたとき、1 つの始点から他のすべての頂点までの距離を求めるのが単一始点最短路(SSSP)問題です。Fibonacci ヒープを使う Dijkstra 法は `O(m + n log n)` 時間かかります。この論文は、*比較・加算モデル*(辺の長さには比較と加算しか許されず、丸めやビット演算は使えない計算モデル)で、期待実行時間 **`O(m + n log log log n)`** を主張しています。`m` が `n log log log n` 以上なら線形時間です。アルゴリズムは乱択ですが *Las Vegas 型* で、停止した実行は必ず正確な距離を返し、乱数が影響するのは実行時間だけです。主な道具は、最小全域木をもとに頂点を領域に分けて各領域に 1 つの「ピボット」を置く分解、ピボット間の短い経路を乱択の標本抽出で保証する仕組み、頂点ごとの補助座標、そして強連結成分の順序付き階層に沿って距離を評価する手続きです。

## 閾値がなぜ重要か

これがここまでで最も重要な発見で、プロジェクト全体の進め方を決めています。

論文は、入力が十分に大きいときにだけ、構成の全体を使います。頂点数 `N` の入力に対して `L_N = ⌈log2(N + 2)⌉` とおくと(Section 2)、次の条件が要ります。

- **外側の構成:** `N > L_N^64`。小さい入力は、Dijkstra 法を実行する基本ケースに回されます。
- **局所の構成**(小さな部分に対して実行): `N > 2 · L_N^4`。小さい部分は、Kruskal 法に似た単純な基本ケースに回されます。

正確な境界を多倍長整数で計算しました([docs/research/thresholds.ja.md](docs/research/thresholds.ja.md))。

| 条件 | 初めて成り立つ `N` |
|---|---|
| 外側、`N > L_N^64` | `589^64 + 1` ≈ 1.9 × 10^177(そのすぐ上の短い区間で再び成り立たなくなり、`N ≥ 590^64 + 1` ≈ 2.2 × 10^177 ではつねに成り立つ) |
| 局所、`N > 2 · L_N^4` | 209,953(`2 · 18^4 = 209,952`) |

| `N` | `L_N` | 外側の構成は動くか | 局所の条件は成り立つか |
|---|---|---|---|
| 10^3 | 10 | いいえ(`L_N^64` ≈ 2^213) | いいえ(`N > 20,000` が必要) |
| 10^5 | 17 | いいえ(≈ 2^262) | いいえ(`N > 167,042` が必要) |
| 10^6 | 20 | いいえ(≈ 2^277) | はい(`N > 320,000`) |
| 10^8 | 27 | いいえ(≈ 2^304) | はい(`N > 1,062,882`) |
| `N < 2^64` のすべて | ≤ 65 | **いいえ**。`L_N^64 ≥ 2^64 > N` だから | — |

つまり、論文に忠実な実装は、**メモリに載るどの入力に対しても、基本ケース(Dijkstra 法)しか実行しません**。そのことは診断情報に記録されます。局所の構成は外側の構成の中からしか呼ばれないので、これも動きません。外側の構成は実装してありますが、論文の閾値のままでは、直接呼び出したときにしか通りません。論文に忠実な入口の時間を測っても、測れるのは Dijkstra 法と少しの前処理であって、論文の新しい考え方ではありません。

構成を正直に調べるために、このプロジェクトでは 3 つのモードを分けています([ADR 0003](docs/adr/0003-three-implementation-modes.ja.md))。

| モード | ディレクトリ | 中身 | 目的 |
|---|---|---|---|
| **A** 論文に忠実(paper-faithful) | `src/paper/` | 閾値は論文に書かれたとおり。オーバーフローしない整数演算で判定する。基本ケースに入るたびに記録する。 | 論文を書かれたとおりに再現する。実際の入力では基本ケースになる。変種 `paper-faithful-d1` は、走査による基本ケースの Dijkstra を二分ヒープの Dijkstra に置き換える(逸脱 D-1、[ADR 0008](docs/adr/0008-mode-a-outer-base-case-variants.ja.md))。 |
| **B** 論文の実験版(paper-experimental) | `src/experimental/paper_experimental/` | 論文と同じ構造と同じ共有部品で、大きさの閾値をより小さく、設定で変えられるようにしたもの。正しさの証明が依存する定数は保つか、新しい大きさから導き直す([thresholds.ja.md §6](docs/research/thresholds.ja.md))。 | 論文の構成(Sec 5〜8)を、メモリに載る大きさで実際に動かし、すべての結果を検証する。正しさを確かめられない入力は失敗として数える。 |
| **C** 実用最適化(practical-optimized) | `src/experimental/practical/` | 正しく、名前を付けて記録してある限り、どんな最適化でもよい。論文のアルゴリズムではない。 | 実用上の速さ。 |

「論文のアルゴリズム」と呼ぶのはモード A だけです。報告する時間にはすべて、基本ケースが処理した頂点と辺の割合を並べて示します。

## はじめかた

必要なもの: macOS または Linux、C++20 のコンパイラ(Apple Clang と LLVM Clang で開発・試験しています)、CMake ≥ 3.24、Ninja、Python ≥ 3.12 のための [uv](https://docs.astral.sh/uv/)。CI と開発に参加する人は、clang-format と clang-tidy も必要です。

```bash
make bootstrap                 # check the toolchain, install what is missing, run `uv sync`, configure the debug preset
                               # (./scripts/bootstrap.sh --check only reports, installs nothing)
make build                     # configure and build the debug preset into build/debug/
make test                      # run the C++ tests (ctest) and the Python tests (pytest)

./build/debug/sssp_gen --list  # list graph generators and weight distributions
./build/debug/sssp_gen --type er --n 1000 --avg-degree 4 --weights uniform_int --seed 1 --out g.txt
./build/debug/sssp_run --graph g.txt --algorithm dijkstra_binary --source 0 --verify

make fetch-paper               # download the paper into .cache/paper/ (never committed)
```

同じシードからは、どの環境でもつねに同じグラフが生成されます。`sssp_run` は 1 つのアルゴリズムをグラフに対して実行し、`--verify` を付けると最短路木の検証器で結果を確かめます。ほかのビルドのプリセット(`release`、`sanitizer`、`coverage`、`ci` など)は [CMakePresets.json](CMakePresets.json) にあります。たとえば `make build PRESET=release` です。開発に参加する前に `make verify` を実行してください([CONTRIBUTING.ja.md](CONTRIBUTING.ja.md) を参照)。

## アルゴリズム

| アルゴリズム | 関数 / 場所 | 重み | 状態 |
|---|---|---|---|
| Bellman–Ford(ラウンド単位。参照実装として使う) | `sssp::baseline::bellman_ford` | `uint64_t`、`double` | 完了 |
| Dijkstra、二分ヒープ(遅延削除) | `sssp::baseline::dijkstra_binary_heap` | `uint64_t`、`double` | 完了 |
| Dijkstra、4-ary ヒープ(decrease-key) | `sssp::baseline::dijkstra_4ary_heap` | `uint64_t`、`double` | 完了 |
| Dijkstra、Fibonacci ヒープ | `sssp::baseline::dijkstra_fibonacci_heap` | `uint64_t`、`double` | 完了 |
| Dijkstra、radix ヒープ | `sssp::baseline::dijkstra_radix_heap` | `uint64_t` のみ | 完了 |
| 論文、Sec 1〜3: 計算モデル、語演算、基本部品(MST、順序付き union–find、LCA / level ancestor、split–findmin) | `src/paper/model/`、`src/paper/primitives/`(モード A) | `uint64_t`、`double` | 実装済み。一部 VERIFIED |
| 論文、Sec 4: 順序付き階層の評価 | `src/paper/hierarchy/`(モード A) | `uint64_t`、`double` | 実装済み。origin と外向き丸めの gap 修正を統合済み(D-35)。許容誤差を変えずに検証 |
| 論文、Sec 5: 局所階層 | `src/paper/local/`(モード A) | `uint64_t`、`double` | 実装済み。大部分が VERIFIED |
| 論文、Sec 6: ピボット間の経路の証明書 | `src/paper/pivots/`(モード A) | `uint64_t`、`double` | 実装済み。一部 VERIFIED |
| 論文、Sec 7: owner ピボットまでの補助距離 | `src/paper/owner/`(モード A) | `uint64_t`、`double` | 実装済み。VERIFIED |
| 論文、Sec 8: 外側の階層と主アルゴリズム(`paper-faithful`、`paper-faithful-d1`) | `src/paper/outer/`、`sssp::paper::paper_sssp`(モード A) | `uint64_t`、`double` | 実装済み。基本ケースの経路は VERIFIED。uint64 補助キーの拡張を統合済み(D-36)。上流処理と double の制約は残る |
| 閾値を設定で変えられる論文の実装 | `sssp::paper_experimental::paper_sssp`(モード B) | `uint64_t`、`double` | 名前付き設定 4 組を登録し差分テスト済み。一般の実数重みの受理範囲には制約がある |
| `practical-local`: 局所階層と階層の評価をもとにした、論文に着想を得た SSSP。外側の構成は無く、論文の実行時間は主張しない | `sssp::practical::local_sssp`(モード C) | `uint64_t`(ベンチマークのランナーは `uint64_t` のみ受け付ける) | 完了 |
| そのほかの実用的な最適化 | モード C | — | 予定 |

状態の言葉は [docs/PAPER_MAPPING.ja.md](docs/PAPER_MAPPING.ja.md) に従います。**VERIFIED** は、独立した参照実装との照合(SSSP 全体なら、最短路木の検証器による確認も)と性質テストを通ったことを指します。**GREEN** は、単体テストは通っているが、その条件をまだ満たしていないか、既知の誤りのためにとどめていることを指します。論文からの逸脱は、すべてそこに `D-<n>` として載せています。

ベースラインはすべて 1 つの走査ループを共有し、このリポジトリで書いたヒープを使い、同じ演算を数えます([docs/design/baselines.ja.md](docs/design/baselines.ja.md))。

## 正しさの確かめかた

速さより正しさを優先します。どの実装も、その実装とコードを共有しない道具で確かめます。

- **独立した参照実装。** Bellman–Ford を使います。Bellman–Ford 自身も、頂点数の少ない重み付き単純グラフを*すべて*列挙し、すべての始点で Floyd–Warshall と照合しています。
- **最短路木の検証器**(`sssp::verify_sssp`)。`dist[source] = 0` であること、距離をまだ縮められる辺が無いこと、木の辺がすべてぴったり(tight)であること、親をたどると始点に戻ること、到達不能な頂点がちょうど無限大になっていることを確かめます。これにより、アルゴリズムを信用せずに結果の正しさを証明できます。
- **厳密な有理数の参照実装。** 浮動小数の入力に対しては、厳密な分数で計算する Python の参照実装(`tests/python/reference/`)と照合します。
- **厳密な比較と、許容誤差つきの比較。** 整数の重みでは完全一致を求めます。`double` の結果は、[docs/design/numerics.ja.md](docs/design/numerics.ja.md) で導いた丸め誤差の上界で比べます。テストを通すために許容誤差を緩めることはせず、どのビルドでも fast-math を無効にしています。
- **演算回数の計数。** `Counted<W>` は重みの型を包んで比較と加算の回数を数え、比較・加算モデルに従っているかを確かめられるようにします。
- **回帰テスト。** 見つけた反例はすべて最小化して `tests/regression/` に残します。
- **独立したレビュー。** コードを書いていないレビュー担当が、構成要素のまとまりごとに誤りを探し、その判定を [docs/reviews/](docs/reviews/) に記録します。
- **黙った代替をしない。** 論文の構成の代わりに直接の探索で入力の一部を処理したときは、必ず `Diagnostics.fallbacks` に記録します。

コードはテストを先に書き、失敗したテストの実行と通ったテストの実行を、タスクごとに `docs/tdd/tasks/` に記録しています。

## ベンチマーク

標準スイートは、完全なゲートを通過したソース `2cf8ceb` を GitHub Actions で計測しました。
系列・重み・次数の32条件、公称サイズ100〜1000000で、計画3456プロセスをすべて試行・終了しました。
完走3130件、失敗326件（6000MiBの仮想アドレス上限下での割り当て失敗262件、プロセスtimeout64件）です。
不完全・中断・未実行は0件で、100万頂点のscan64件は別の明示的な除外です。
各条件の全アルゴリズム・設定・サイズ・検証済みビルド2種を同じVMで実行しました。
全件の再監査と、解析ソース`de5ef23`による解析専用run 46792837251が成功しました。計測元とは別に記録しています。成果物のhashとプロセス一覧は
[cohort manifest](results/summary/standard/cohort.json)に保持しています。

[スケーリング報告](docs/reports/scaling.ja.md)に実際の当てはめ、操作数、当てはめ拒否を掲載し、[解析パッケージ](results/summary/standard/analysis/README.ja.md)にCSV全7件を元のバイト列のまま保存しています。元のreport runnerの通信断は原因不明のまま記録し、成功した再解析は同じ32成果物を再監査して再計測せずに処理しました。解析ソースの通常CI 46792835194とsanitizer 46792839352も成功しています。事前に選んだER/constant/d4の比較は11設定すべてを含み、完全な時間サイズが3点だけのMode B 2系列は当てはめ拒否を維持しています。

手順は前もって決めてあります([docs/design/benchmark_protocol.ja.md](docs/design/benchmark_protocol.ja.md))。診断機能を外した Release ビルドを使うこと。すべてのアルゴリズムで、同じ CSR グラフ、同じ入力、同じマシン、同じウォームアップと反復回数にすること。グラフの構築は計時に含めないこと。結果は検証を通ったものだけを数えること。環境の情報を結果と一緒に保存すること。中央値、平均、p95、標準偏差、標本数を報告すること。速度比は二分ヒープの Dijkstra を基準にすること。論文のアルゴリズムの時間には、基本ケースの割合を並べて示すこと。

時間は診断 OFF の Release ビルドで測ります(始点ごとにウォームアップ 1 回と試行 5 回、始点は 2 個)。
演算回数は別の診断 ON ビルドで、始点ごとに 3 回記録します。graph seed と solver seed はともに 1 固定です。
時間の標本数は 10 個なので p95 は参考値です。プロセスごとの上限は 120 秒、仮想アドレス空間 6000MiB です。
失敗・不完全なプロセスは受理した標本と別に記録し、fallback 割合は理由ごとに元の入力と縮約後の分母を併記します。

共有 VM の値は探索的な観測です。専用マシンの性能、入力・seed の乱択に関する期待時間、論文の計算量は証明しません。
このサイズではモード A は常に記録付きの基本ケースを使います。アーティファクトの検査、失敗の範囲、進捗は
[現在の再現評価](docs/reports/reproduction.ja.md) を参照してください。

各スイートは `make benchmark-smoke`、`make benchmark`、`make benchmark-full` でも実行でき、
`make report` で集計し、`make scaling` で当てはめます。今回の続行では Linux のビルド・テスト・計測・解析を Actions で行います。

## リポジトリの構成

| パス | 中身 |
|---|---|
| `include/sssp/` | 公開ヘッダ: グラフの型(`CsrGraph`)、結果(`SsspResult`、`Diagnostics`)、ベースライン、論文の入口、生成器、入出力、検証、ベンチマークのランナー |
| `src/baseline/` | Bellman–Ford と Dijkstra の各版、およびそのヒープ |
| `src/graph/`, `src/verify/` | グラフの入出力と生成器、最短路の検証 |
| `src/paper/` | モード A、論文に忠実な実装: `model/`、`primitives/`、`hierarchy/`、`local/`、`pivots/`、`owner/`、`outer/` |
| `src/experimental/` | モード B(`paper_experimental/`)とモード C(`practical/`) |
| `src/bench_runner/` | `sssp_bench_runner` の中身になる、ベンチマークのランナーのライブラリ |
| `tools/` | コマンドラインツール(`sssp_gen`、`sssp_run`、`sssp_bench_runner`) |
| `tests/` | C++ のテスト(Catch2: unit、integration、differential、property、regression)と Python のテスト(pytest) |
| `benchmarks/`, `scripts/` | ベンチマークのドライバとスクリプト(環境構築、論文の取得、ベンチマークの実行、集計、スケーリングの当てはめ) |
| `docs/` | 研究ノート、論文とコードの対応表、設計文書、決定の記録、レビュー、報告、タスクの管理 |

## 文書

まず [docs/README.ja.md](docs/README.ja.md) を読んでください。`docs/` の下の各文書が何で、誰のためのもので、どの順に読むとよいかを説明しています。ほとんどの文書は、英語、日本語(`.ja.md`)、簡体字中国語(`.zh-CN.md`)の版が同じ場所に並んでいます。作業用のファイル(タスクの一覧、進捗の記録)と元のレビュー担当者の報告は英語版だけです。現在の正しさ・再現レポートには 3 言語の版があります。

## 関連研究

この問題設定(無向、非負の実数重み、比較・加算モデル)でのこれまでの最良の上界には、Duan, Mao, Shu, Yin(FOCS 2023、乱択で `O(m √(log n · log log n))`)、その脱乱択化である Yan(SOSA 2026)、Kadria と Roditty の 2026 年のプレプリントがあります。古典的な比較の基準は、Fibonacci ヒープの Dijkstra 法、整数重みに対する Thorup の線形時間アルゴリズム(1999)、Pettie と Ramachandran(2005)です。同じ論文の公開実装はほかにも少なくとも 1 つあります。[docs/research/prior_work_and_oss.ja.md](docs/research/prior_work_and_oss.ja.md) に、これらの研究と既存のオープンソースのコードを、ライセンスと比較可能性の注記つきでまとめています。

## 引用

このソフトウェアを使う場合は、元の論文と、必要に応じてこのソフトウェアを引用してください。

```bibtex
@misc{gholami2026linear,
  title         = {Linear Single-Source Shortest Path, Almost},
  author        = {Gholami, Iman and Hajiaghayi, MohammadTaghi},
  year          = {2026},
  eprint        = {2611.34911},
  archivePrefix = {arXiv},
  note          = {Version 1}
}
```

ソフトウェア自体の引用情報は [CITATION.cff](CITATION.cff) にあります。

## ライセンス

このリポジトリのコードと文書は [MIT License](LICENSE) で公開しています。

論文は**含めていません**。arXiv は再配布を認めないライセンスで論文を配布しているため、`make fetch-paper` で git の管理外の `.cache/paper/` に取得します([ADR 0005](docs/adr/0005-paper-not-redistributed.ja.md))。このリポジトリの文書は、論文を引用・転載する代わりに、節・補題・アルゴリズムの番号で参照しています。

## 免責

これは独立した再現です。論文の著者とは関係がなく、著者の承認も受けていません。実装や論文の読み方の誤りは、すべて私たちの責任です。ここでの結果が論文と食い違うときは、まずこちらの再現を疑います。そうした問題や論文からの逸脱は、[docs/PAPER_MAPPING.ja.md](docs/PAPER_MAPPING.ja.md) と [docs/adr/](docs/adr/) で公開して記録します。
