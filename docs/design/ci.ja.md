# CI 設計（GitHub Actions）

[English](ci.md) | **日本語** | [简体中文](ci.zh-CN.md)

この文書は `.github/workflows/` の4本の workflow と、`scripts/bootstrap.sh`・`scripts/coverage.sh` の設計をまとめる。
ローカルの品質ゲートは `make verify` で、CI はそれと同じコマンド（CMake preset、ctest、ruff、pytest）をなぞる。

## Workflow 一覧

| ファイル | 起動条件 | 内容 |
|---|---|---|
| `ci.yml` | `push`（main）、`pull_request`、手動 | lint（clang-format / clang-tidy / ruff）、`ci`（Debug, `-Werror`）と `ci-release`（Release, `-Werror`）のビルド、CTest をラベル別、pytest |
| `sanitizer.yml` | `push`（main）、`pull_request`、週1回、手動 | `sanitizer` preset（ASan + UBSan）。Linux では LeakSanitizer も有効 |
| `benchmark.yml` | `push`（main、コード変更時）、手動（入力あり）、週1回 | push は smoke、schedule は standard、手動は suite を選択。CSV/JSONL を artifact に保存し Summary に要約 |
| `release.yml` | `v*` タグの push | テスト → `ci-release` ビルド → `tools/` のバイナリを tar.gz 化 → SHA-256 → GitHub Release に添付 |

### ci.yml

- **matrix**: `os = [macos-26, ubuntu-26.04]` × `preset = [ci, ci-release]` × `shard = [labels, slow-1, slow-2]`（`fail-fast: false`）。`labels` の shard は、ラベルごとの段と pytest を回す。`slow-1` と `slow-2` の shard は、`<category>-slow` のテストを `ctest -I <n>,,2`（選んだテストのうち、n 番目から数えて 1 つおき）で分け合い、それぞれ別の runner で回す。これで、各ジョブが 45 分の上限に収まる。2 つの shard は重ならず、合わせて slow のテスト全部を覆う。
- **CTest はラベルごとに別ステップ**: `unit`、`integration`、`differential`、`property`、`regression`。
  - `-L '^unit$'` のように完全一致の正規表現で指定する。
  - `--no-tests=ignore` を付けるので、テストが0件のラベルでは失敗しない。
  - 最後に、どのラベルも付いていないテストを拾う `-LE` のステップがある（付け忘れの安全網）。
  - 1つのラベルが落ちても、残りのラベルは実行する（`!cancelled() && steps.build.outcome == 'success'`）。
- **pytest** は `ci` preset のジョブでだけ回す（`tests/harness`、`tests/python`）。テストが0件のとき（終了コード 5）は成功扱いにする。
- **lint** は Ubuntu だけで回す。
  - clang-format は `git ls-files` の C++ ファイルに `--dry-run --Werror`。
  - clang-tidy は `make tidy PRESET=ci`（`src/`、`tools/` が対象）。`.clang-tidy` の `WarningsAsErrors` で失敗させる。
  - ruff は `check` と `format --check`。
- **`ci result` ジョブ**: すべてのジョブの結果を1つにまとめる。ブランチ保護の必須チェックには、matrix で名前が変わるジョブではなく、これを指定する。
- 失敗時は `build/<preset>/Testing/Temporary/` を artifact として保存する。

### sanitizer.yml

- **matrix**: `os = [ubuntu-26.04, macos-26]` × `shard = [fast, slow-1, slow-2, slow-3]`（`fail-fast: false`）。各 shard は自分の runner で configure とビルドを行い（ビルドは約 7 分）、重ならないテストの一部を回す。これで、27 分 / 39 分かかっていた 1 つのジョブが、並列の 4 つになる。
  - `fast`: slow でないラベル（`-L '^(unit|integration|differential|property|regression)$'`）と、ラベルの無いテストを拾う段（`-LE '^(unit|integration|differential|property|regression)(-slow)?$'`）。
  - `slow-1`、`slow-2`、`slow-3`: `<category>-slow` のテスト（`-L '^(unit|integration|differential|property|regression)-slow$'`）を `ctest -I <n>,,3` で分ける。slow のテストが実行時間の約 95% を占め、選んだテストを 3 つおきに 1 つの shard へ渡すので、3 つの shard の所要時間はおおむね揃う。
  - どのテストも、ちょうど 1 つの shard で回る。`fast` と slow の shard のラベルの組は重ならず、`-LE` の段が既知のラベルを持たないテストを拾い、`-I 1,,3` / `2,,3` / `3,,3` が slow の選択を分割する。失敗した shard の CTest のログは `sanitizer-logs-<os>-<shard>` として保存する。

- `ASAN_OPTIONS` は OS ごとに分ける。
  - Linux: `detect_leaks=1`（LeakSanitizer 有効）、`strict_string_checks`、`detect_stack_use_after_return`、`check_initialization_order` など。
  - macOS: `detect_leaks=0`。Apple clang の ASan は macOS で LeakSanitizer に対応していない。リークの検出は Linux のジョブが担う。
- `UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1`。preset 側でも `-fno-sanitize-recover=undefined` を指定しているので、UB は必ず失敗になる。
- Linux では `vm.mmap_rnd_bits=28` に下げる。新しいカーネルでは ASLR のエントロピーが大きく、ASan の shadow mapping が壊れる既知の問題がある（clang 22 では起きにくいが、念のため）。

### benchmark.yml

- **GitHub-hosted runner で測った値は、性能回帰の判定に使わない。** runner は共有 VM で、CPU の型番、隣のジョブの負荷、ターボ周波数が毎回変わる。この workflow の役割は次の2つだけである。
  - ベンチマークのパイプラインが壊れていないことを確かめる（smoke）。
  - おおまかな傾向を見る。
  - 論文の再現に関する主張や回帰の判定は、固定した専用マシンで `make benchmark` を回した結果で行う（`benchmark` skill の手順に従う）。
- **suite の決まり方**: push → `smoke`、schedule → `standard`、workflow_dispatch → 入力 `suite`（`smoke` / `standard` / `full`）。
- **実行するコマンド**: `./scripts/run_benchmarks.sh <suite>` を直接呼ぶ。smoke のときだけ `--allow-missing-runner` を付ける。
  - スクリプトが自分で `release` と `release-diag` を configure・ビルドする（`BENCH_BUILDS` で絞れる）。
  - ベンチランナー（`build/<preset>/sssp_bench_runner`）がまだ無いと、smoke はビルドだけ確かめて「計測をスキップしました」と出し、exit 0 で終わる。CI はこれを検出して Summary に「未実装」と書く。
  - Makefile の `benchmark-smoke` はこのフラグを付けないので、CI ではスクリプトを直接呼んでいる。
  - 終了コード: 0 は正常（timeout とメモリ超過は記録するだけ）、1 はジョブの異常終了・スキーマ違反・ビルド失敗、2 は引数の誤りかランナー不在（standard / full）。ランナーができるまでは、週1回の standard は exit 2 で失敗する。
- **計測が走ったとき**は、続けて `make report`（`scripts/analyze_results.py`）で `results/summary/*.csv` と `docs/reports/figures/*.png` を作る。データが無いときは「データなし」と出して exit 0 で終わる。
- **手動実行の入力**: `runner`（`ubuntu-26.04` / `macos-26`）、`bench_timeout`（秒。`BENCH_TIMEOUT`）、`algorithms` / `graph_types` / `sizes` / `builds` / `params` / `order_seed`（それぞれ `BENCH_ALGORITHMS` / `BENCH_GRAPH_TYPES` / `BENCH_SIZES` / `BENCH_BUILDS` / `BENCH_PARAMS` / `BENCH_ORDER_SEED`）。
  - 空の入力は環境変数に入れず、スクリプトの既定値に任せる。仕様は `docs/design/benchmark_runner_cli.md` §5 にある。
  - 入力は必ず `env:` 経由で渡し、`run:` に直接展開しない（シェルインジェクション対策）。整数かどうか、使える文字（英数字と `_.,=:+-`）だけかを検証してから使う。
- **`scripts/run_benchmarks.sh` 自体が無いとき**も失敗させない。Summary に「未実装」と書いて成功で終える。
- **artifact**（30日保存）: `results/raw/`（`<run_id>.jsonl`、`.env.json`、`.env-end.json`、`.plan.tsv`）、`results/**/*.csv`、`results/**/*.jsonl`、`docs/reports/figures/*.png`。Summary には、実行中に生成された CSV / JSONL の一覧（行数、バイト数）と、CSV の先頭30行を載せる。
- `full` のときだけ `timeout-minutes` を 350 にする（GitHub-hosted の上限は 360 分）。それ以外は 90 分。

### release.yml

1. `wip/release-*` への push と `v*` に一致する tag がcandidateを準備し、`workflow_dispatch` は明示的なversionと任意の正確なcommit refを受け取る。versionと解決後のrefを検証する。manualと `wip/release-*` のrunはartifactを準備するだけで公開しない。
2. Ubuntu（`linux-x86_64`）と macOS（`macos-arm64`）で、Python 3.12の `ci-release` をconfigure、build、CTest、pytestの順で実行する。Python検査には `SSSP_BUILD_DIR=build/ci-release` を渡し、失敗はfatalとする。
3. 3つのtool `sssp_gen`、`sssp_run`、`sssp_bench_runner` に `README.md`、`LICENSE`、`CITATION.cff`、`RELEASE_NOTES.md`、`RELEASE_NOTES.ja.md`、`RELEASE_NOTES.zh-CN.md`、`BUILD_INFO.json`、`BUILD_INFO.txt`、`DEPENDENCIES.txt`、`RUNTIME_DEPENDENCIES.txt`、`MANIFEST.json` を同梱する。archiveのversion、source commit、platformを検証し、展開後packageをsmoke-testする。
4. 各platformはarchive、archiveの`.sha256`、smoke recordを30日保存のworkflow artifactとしてuploadする。tag runは全archive checksumを検証し、外付け `SHA256SUMS`、archive、各`.sha256`、smoke recordをGitHub Release draftとして作成する。公開や既存assetのclobberは行わず、maintainerがhashを審査してから公開する。
5. `-` を含むtag（`v0.1.0-rc.1`など）はpre-releaseとして扱う。正確なbuild値は `BUILD_INFO.json`/`.txt` と `MANIFEST.json` に記録し、`SHA256SUMS`はarchive内ではなくRelease添付にする。

- 途中で止まった Release は困るので、`concurrency` は `cancel-in-progress: false` にしている（4本のうち、これだけが例外）。
- キャッシュは `actions/cache/restore`（読むだけ）で、タグからはキャッシュに書き込まない。
- **注意**: `ci-release` preset は `-Werror` と合わせて `SSSP_DIAGNOSTICS=OFF`（計測に使う `release` preset と同じ）を指定しているので、配布するバイナリに診断カウンタは入らない。

## 共通の方針

### セキュリティ

- **Action はすべてコミット SHA で固定**し、`# vX.Y.Z` のコメントを付ける（下表）。SHA は `gh api repos/<owner>/<repo>/git/ref/tags/<tag>` で取得した。object の type が `tag`（annotated tag）なら `git/tags/<sha>` を辿り、さらに `gh api repos/<owner>/<repo>/commits/<tag>` で commit SHA と一致することを確かめた。
- **`permissions:`** は workflow の既定を `contents: read` にする。書き込み権限は、`release.yml` の `draft` ジョブの `contents: write` だけ。
- **`pull_request_target` は使わない。** fork からの未信頼な PR は `pull_request` で走るので、Secrets は渡らず、トークンは読み取り専用になる。
- `actions/checkout` は `persist-credentials: false` にする（後のステップにトークンを残さない）。
- `workflow_dispatch` の入力とタグ名は、`env:` 経由で渡し、形式を検証してから使う。

### 固定した Action（2026-11-27 に確認）

| Action | バージョン | コミット SHA |
|---|---|---|
| `actions/checkout` | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `actions/cache`（`/restore` を含む） | v6.1.0 | `55cc8345863c7cc4c66a329aec7e433d2d1c52a9` |
| `actions/upload-artifact` | v7.0.2 | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| `actions/download-artifact` | v8.0.2 | `9000827ccba6bdab643e8b6fd33ac0654aef8333` |
| `astral-sh/setup-uv` | v10.4.0 | `1db35dd8eee11c5894872e0b383ae6c406cf738d` |

5つともタグは lightweight tag だった（`git/ref/tags` の object がそのまま commit）。更新するときは、同じ手順で SHA を取り直し、コメントのバージョンもそろえる。Dependabot（`package-ecosystem: github-actions`）を入れると、SHA 固定のまま更新 PR を受け取れる。

### Runner ラベル

| 用途 | ラベル | 中身 |
|---|---|---|
| macOS | `macos-26` | macOS 26、arm64（Apple Silicon）。`macos-latest` も現在は同じイメージだが、勝手に切り替わらないようにバージョンで固定する |
| Linux | `ubuntu-26.04` | Ubuntu 26.04 LTS、x64。最新の LTS。`ubuntu-latest` の行き先は移行中で資料によって違う（下記）ため、バージョンで固定する |

確認元:

- GitHub Docs「GitHub-hosted runners reference」: https://docs.github.com/en/actions/reference/runners/github-hosted-runners
  - 表の原稿: https://github.com/github/docs/blob/main/data/reusables/actions/supported-github-runners.md
  - 公開リポジトリ向けの標準 runner として、Linux x64 に `ubuntu-latest`, `ubuntu-24.04`, `ubuntu-22.04`, `ubuntu-26.04`、macOS arm64 に `macos-latest`, `macos-15`, `macos-26` が載っている。
  - Docs では `ubuntu-latest` のリンク先が Ubuntu 24.04、runner-images の README では 26.04 で、食い違っている（2026-11-27 時点）。
- actions/runner-images の README（イメージとラベルの対応表）: https://github.com/actions/runner-images
  - `ubuntu-latest` or `ubuntu-26.04`（x64）、`macos-latest`, `macos-26` or `macos-26-xlarge`（arm64）と記載されている。
  - Intel の macOS は `macos-26-intel` / `macos-15-intel`。
- Ubuntu 26.04 イメージに入っているツールの版: https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2604-Readme.md
  - Clang / clang-format / clang-tidy: 20.1.8、21.1.8、22.1.2。CMake 4.5.0。Ninja 1.13.2。
- macOS 26 arm64 イメージ: https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md
  - Apple clang 21.0.0（Xcode）。Homebrew の llvm@20。CMake 4.5.0。Ninja 1.13.2。

### コンパイラ

- **Ubuntu**: apt の `clang-22` / `clang-format-22` / `clang-tidy-22`。メジャー版は workflow の `LLVM_MAJOR` で明示する。
  - イメージに入っていればそれを使い、無いときだけ `apt-get install` する。
  - clang-format は版によって整形結果が変わる。ローカル（Homebrew llvm 22.x）とメジャー版をそろえるために 22 にしている。Homebrew の llvm のメジャー版が上がったら、`LLVM_MAJOR` も一緒に上げる。
- **macOS**: Xcode の Apple clang（既定の `c++`）。ninja がイメージに無いときだけ `brew install ninja` する。

### キャッシュ

- **FetchContent**（Catch2、Google Benchmark）: `cmake --preset <p> -DFETCHCONTENT_BASE_DIR=$GITHUB_WORKSPACE/.cache/fetchcontent/<p>` で、ダウンロード先を preset ごとのディレクトリにし、それを `actions/cache` で保存する。
  - キーは `OS-arch-preset-hash(cmake/Dependencies.cmake)`。依存のバージョンや SHA256 を変えると、キャッシュも自動で切り替わる。
  - `.cache/` は `.gitignore` 済みで、ruff の対象外。
  - `benchmark.yml` だけは、`run_benchmarks.sh` が自分で configure するので `-D` を渡せない。代わりに `build/*/_deps/*-src` と `*-subbuild` をキャッシュする（ベストエフォート）。
- **uv**: `astral-sh/setup-uv` の `enable-cache: true`、`cache-dependency-glob: uv.lock`。`uv sync --locked` で、lock とずれていたら失敗させる。Python は `UV_PYTHON=3.12` に固定する。

### concurrency、timeout、paths filter

- `concurrency.group = <workflow>-<ref>-<inputs.ref>`（benchmark は `<workflow>-<ref>-<inputs.runner>-<inputs.suite>`）、`cancel-in-progress: true`。`inputs` の部分があるので、並べて手動で起動した実行が互いを取り消さない。同じブランチや PR に新しい push が来たら、古い実行を止める。release だけは例外（上記）。
- すべてのジョブに `timeout-minutes` を付ける（lint 25、ビルド 45、sanitizer 60、release 60、benchmark 90 / full 350）。
- `ci.yml` と `sanitizer.yml` は `paths-ignore: docs/**, **/*.md, LICENSE, .gitignore`。ドキュメントだけの変更ではビルドしない。
  - **注意**: paths filter で workflow が起動しなかった PR では、必須チェックが「保留」のままになる。ブランチ保護で `ci result` を必須にするなら、「docs だけの PR はチェックを要求しない」設定にするか、paths filter をジョブ側の判定に移す。
- `benchmark.yml` の push は、コード（`src/`、`include/`、`tools/`、`benchmarks/`、`scripts/`、CMake、uv の lock）が変わったときだけ起動する。

## ローカル用スクリプト

### scripts/bootstrap.sh

- `uname -s` / `uname -m` で、macOS arm64（Homebrew は `/opt/homebrew`）、macOS x86_64（`/usr/local`。Rosetta 上なら警告）、Linux を判定する。
- macOS: `cmake`、`ninja`、`llvm`、`uv` を確認し、無いものだけ `brew install` する。
  - 別の方法で入っているもの（例: 公式インストーラで `~/.local/bin` に入れた uv）は、PATH で見つかればそれで良しとする。
  - Homebrew の llvm は keg-only で PATH に載らない。Makefile と `coverage.sh` はパスで探す。
- Linux: apt で `cmake`、`ninja-build`、`clang-22`、`clang-format-22`、`clang-tidy-22`、`llvm-22` を確認し、無いものを入れる。版つきのパッケージが無いときは、版なしの `clang` などに切り替える。
  - uv は apt に無い。リモートのスクリプトをシェルに流し込む導入は勝手にせず、手順の URL を案内するだけにする。
- `--check` を付けると、確認だけして何も入れない（足りなければ終了コード 1）。
- 冪等で、何度実行しても同じ状態になる。最後に `uv sync` を実行する。

### scripts/coverage.sh（`make coverage`）

1. `coverage` preset を configure してビルドし、`LLVM_PROFILE_FILE=build/coverage/coverage/profraw/%p-%m.profraw` を付けて ctest を回す。
2. `llvm-profdata merge -sparse` でまとめ、`llvm-cov report` の結果を `build/coverage/coverage/summary.txt` に書く。`--html` を付けると HTML、`--lcov` を付けると lcov も出す。
3. `_deps/`、`tests/`、`benchmarks/` は集計から外す。
4. LLVM のツールは次の順で探す。
   - `$LLVM_PROFDATA` / `$LLVM_COV`
   - CMakeCache のコンパイラと同じディレクトリ
   - Apple clang なら `xcrun --find`
   - Linux なら `llvm-*-<major>` または `/usr/lib/llvm-<major>/bin`
   - Homebrew の llvm
   - PATH
   - `.profraw` の形式は LLVM の版ごとに違うので、コンパイラと同じ版のツールを使う必要がある。

## タスクのブランチの検査を退避する

CLAUDE.md（「Quality gate」）では、タスクのブランチの全体の検査を、手元の機械ではなく GitHub Actions で回してよい。道具は `scripts/ci/` にある。細かな手順は `git-workflow` の skill（`.claude/skills/git-workflow/SKILL.md`）にある。

| 道具 | すること |
|---|---|
| `scripts/ci/offload.sh <name> [<sha>]` | public-safety の検査、`wip/<name>` への force を使わない push、`ci` と `sanitizer` の起動 |
| `scripts/ci/wait.py <sha>... [--since ISO]` | 少ない API の呼び出しで、それらの実行を待つ。終了コードは、すべて `success` のときだけ 0 |
| `scripts/ci/changed_tidy.sh <base>` | `<base>..HEAD` で変わった `src/` と `tools/` の `.cpp` に clang-tidy をかける。設定は `make tidy` と同じ（`build/<preset>/compile_commands.json`） |

1. 手元では、最小の検査を回す。そのタスクのテスト、`make format-check`、`scripts/ci/changed_tidy.sh main`、`uv run python scripts/tdd.py check`。
2. `scripts/ci/offload.sh <name>`
   - main との merge base から変わったファイル（`<sha>` の時点の中身）に `scripts/check_public_safety.py` をかけ、コミットのメッセージにローカルのパスが無いかを確かめる。何か見つかれば、push の前に止まる。
   - `wip/<name>` に force を使わずに push する。そのブランチがすでにあり、`<sha>` の祖先でなければ、代わりに `wip/<name>-<sha7>` に push する。
   - push 先は `SSSP_REPO_URL`、無ければ `origin`。remote の追加や変更は一切しない。
   - `ci` と `sanitizer` について、`gh workflow run <workflow>.yml --ref main -f os=ubuntu -f ref=<sha>` を回す。`--ref main` はワークフローの定義を main から取るため、`ref` は検査するコミット、`os=ubuntu` は macOS のジョブを外すため（macOS の runner は詰まりやすい）。
   - `ref=... sha=... since=...` と、待つためのコマンドを出力する。`SSSP_DRY_RUN=1` にすると、push と起動のコマンドを回さずに表示する。
3. `scripts/ci/wait.py <sha> --since <since>`
   - 起動した実行の表題（`run-name`）は `<workflow> <sha> os=<os>`、たとえば `ci <sha> os=ubuntu`。表題の中の SHA で実行を照合する。
   - 90 秒ごとに、ワークフローごとに1回だけ `gh run list` を呼び、すべての SHA をまとめて判定する。`gh run watch` を何本も同時に回したら、GitHub の API の上限（1時間に 5000 回）に達した。
   - `--since` 以後に作られた実行だけを数える。これで、同じ SHA の古い実行（取り消されたものなど）を、新しい実行と取り違えない。
   - SHA ごとに `<sha7> GREEN` か `<sha7> RED` を出力する。終了コードは、すべての実行が `success` なら 0、そうでなければ 1、時間切れ（`--timeout-min`、既定 240）かリポジトリが分からないときは 2。リポジトリは `SSSP_REPO`（`owner/name`）か `gh repo view` から取る。
4. 両方が green になったら、`git merge --no-ff` でブランチを main に統合し、そのあと `wip/<name>` を消す。

この流れには、次のワークフローの設定が要る。
- `concurrency.group` に `inputs.ref`（benchmark では runner と suite）を入れる。入れないと、並べて起動した実行が互いを取り消す。
- ビルドのジョブの matrix の `shard = [labels, slow-1, slow-2]`（上の ci.yml を参照）と、sanitizer のジョブの `shard = [fast, slow-1, slow-2, slow-3]`（上の sanitizer.yml を参照）。timeout を延ばす代わりに、shard を足す。

## actionlint での検証

```bash
actionlint .github/workflows/*.yml
```

- actionlint 1.7.12（2026-11-27 時点の最新版）は、`ubuntu-26.04` ラベルをまだ知らず、`runner-label` エラーを出す。`ubuntu-26.04` は runner-images の表に GA として載っているので、これは actionlint 側の更新待ちである。
- それまでは、次の設定を一時ファイルに置き、`-config-file` で渡して検証する。リポジトリには置かない。

```yaml
self-hosted-runner:
  labels: [ubuntu-26.04]
```

- shellcheck が入っていれば、actionlint は `run:` の中身も検査する。

## Python でのビルド済みツールの検証

`ci.yml` は実際の preset の場所を `SSSP_BUILD_DIR` で渡す。実ランナー/schema 検査と
厳密なクロス言語検査の両方がこれを使う。明示的に指定した実行ファイルが無ければ失敗し、
未ビルドのローカル debug 既定だけはスキップできる。標準ワークフローは、検証済みバイナリを
保存する前に release の実際の CLI/schema・クロス言語相互運用を検査する。両重み型の
一定重み入力で Mode B の4設定も確認する。これらはテストであり、報告する実測値ではない。

CI 定義を変えた場合は WIP ref の定義から dispatch して変更を検査する。`wait.py` は
定義の ref をまたいで dispatch を一覧にし、引き続きタイトルのソース SHA と `--since`
で選ぶ。全 SHA に対し workflow ごと・poll ごと1回の照会を保つ。以前の統合ソース
(2c44d5d、job 142925675988) の Python は880件成功・16件スキップだった。
ランナー13件とクロス言語モジュールは、未ビルドの debug を選んでいた。スキップは成功と
数えない。修正の実際の Linux 証拠は P0-CI-BUILT-TOOLS を参照。

実ツール検査は Debug の `ci` と Release の `ci-release` の両方で実行する。schema 検査は診断 ON なら ops/counters が非 null、OFF なら null であることを必須とし、diagnostics_enabled を含む全環境フィールドが実際のビルド情報と一致することも検査する。Debug だけを仮定したテストを、どちらのモードも弱めずに置き換える。

2cf8ceb の Debug job 142952746362 は988件成功・2件スキップ、Release job
142952746283 は104件成功・スキップなしだった。パス選択の mock 検査だけでなく、実際の
実行ファイルを呼び出した結果である。残る Debug のスキップは、Linux 上の Apple Silicon
照会と、一時ディレクトリが /tmp 以下にある場合の既存 harness ポリシーテストによる。
workflow 全体の結論は、この完了した job の結果と区別する。

## 重複を除いた行カバレッジの集計

2c44d5d の coverage 46726451195 は全1650件の CTest に成功し、その後の集計で失敗した。
LLVM 22 は DA を主ソースの行マッピング、LF/LH を集約値から出力するため、テンプレートや
展開で値が異なる場合がある。正規化処理は、元の LF/LH と HTML index、DA と主ソース各行を
照合し、入れ子のインスタンス表を除く。生データを保存し、集約値の変更をすべて記録する。

元の実行には profile hash 不一致214件の警告もあった。LLVM は該当関数のマッピングを省く
場合があるため、同じ計測用バイナリから `-empty-profile` でも実行可能行の全体を出力する。
実測 profile にない行は分母に未実行として残す。人工的なゼロはマッピング一覧を示すだけで、
テスト実行の証拠にはしない。丸める前の90%基準は変えない。明示的インスタンス化だけの
CPP 4件（model の length/random、primitives の dijkstra/split_findmin）は LF 正規化
ソース hash を固定し、対応する実行可能ヘッダーを必須にする。hash の変更や他の翻訳単位の
欠落は失敗とし、実行可能行は除去しない。割合の確定には新しい Actions 実行が必要である。

LLVM 22 の一次資料：[LCOV exporter](https://github.com/llvm/llvm-project/blob/llvmorg-22.1.0/llvm/tools/llvm-cov/CoverageExporterLcov.cpp)、
[profile 読み込み](https://github.com/llvm/llvm-project/blob/llvmorg-22.1.0/llvm/lib/ProfileData/Coverage/CoverageMapping.cpp)、
[empty-profile オプション](https://github.com/llvm/llvm-project/blob/llvmorg-22.1.0/llvm/tools/llvm-cov/CodeCoverage.cpp)。
