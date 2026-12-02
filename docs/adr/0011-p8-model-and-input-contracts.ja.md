# ADR 0011：P8のモデル境界と階層の入力契約

[English](0011-p8-model-and-input-contracts.md) | **日本語** | [简体中文](0011-p8-model-and-input-contracts.zh-CN.md)

状態：契約を採用、2026-12-02。実行結果の受け入れとは別である。
関連：[P8判定基準](../reports/p8-claims.ja.md)、ADR 0009/0010、Q-43/45/50/86/88–92。

厳密演算の試作を独立したgeneric境界として追加し、既存Len・グラフ型・整数/double API・
SSSPパイプラインを置き換えない。有限backendはcopy/add/compare/equalを提供し、generic層で
別のinfinity、逐次doubling、signed pairを扱う。比較はcross-addで行い、scalar差分、実数の
bit・log・添字化を公開しない。有界有理数の試験backendと抽象演算台帳はbit費用と分離する。
任意実数の実装や完全再現の達成とは呼ばない。

Q-50は現行の表現を採用する。縮約後の高さはunit nu、元の高さは別のmetadataに残し、接続定数を
2c0とする。付け替えたlinkはlength <= c0*h < 2c0*nuを満たす。この選択でコードを変更せず、
数値制限も解消扱いしない。

`evaluate_normalized`と`PortionedEvaluator`は、`normalize`と`order_children`を通し、以後の
不変条件を呼出し側が保ったIRを要求する。struct自体は変更可能で、C++型が不変性を保証する
わけではない。手製・変更後のIRの全内容検査は保証しない。`evaluate`はIRを構築するが、
H1/H3/H6とprotected-targetの仮定は入力・呼出し側の責務であり、数学的前提の完全な検査器ではない。

c0は文書化した固定接続定数のままとする。非常に大きい有限c0による膨大なslot数を非停止と
混同せず、小さいcapを論文の条件として追加しない。呼出し側がc0を変数とする場合はその費用を
計上する。既存builderの小さい固定値は保つ。

protected-stateとSec 8.1のoracleはテストに保持し、未計上の最短路計算や全検査を本番へ加えない。
検出した数値domain拒否と内部不変条件エラーを分け、未出力の`logic_error`を一律に
`domain_error`へ変更して不具合を隠さない。

Q-43は既存multi-word実装と台帳を照合する。Q-88は外側adapterがD-9を拒否する間、誤ったHを
使う実行時欠陥ではない。将来D-9を有効にする際は`projected.instance.t`確定後にHを導出する。
D-10の再試行上限は論文の上限なし乱数語モデルと分け、新しい外側変種は有効化しない。

試作・検索修正・追加テストは実際のTDDと同一ソースのCI/sanitizerを要求する。このADR自体は
新しいCI成功を主張しない。Q-92のatom条件は必要条件で、radial分岐の発生保証ではない。
飽和・丸め・wide key・全依存関係の処理量・理想乱数の義務は残る。ADR 0009/0010を置き換えず、
今回の契約・調査方針を変更する場合は新しいADRを必要とする。
