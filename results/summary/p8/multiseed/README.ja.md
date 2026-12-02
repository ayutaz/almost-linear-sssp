# P8の派生解析アーカイブ

[English](README.md) | **日本語** | [简体中文](README.zh-CN.md)

`pilot/` と `main/` は別のコホートで、解析はGitHub Actionsで行った。
梱包時にfitを再計算していない。[結果報告](../../../../docs/reports/p8-results.ja.md)と
[本実験の登録済み計画](../../../../docs/design/p8-protocol.ja.md)を参照。

各ディレクトリの `data-manifest.json` は、提供元artifact ID、ZIP digest、取得した全memberのhash、
元の `analysis.json` のバイト数とSHA256を記録する。`analysis.parts` の順でファイルを連結し、
gzip展開すると元JSONをバイト単位で復元できる。`fits.json` は元の `fits` オブジェクトを
JSONの空白のみ正規化したもの。inventoryとprovenanceは原本バイトを保持し、Git属性で改行変換を無効化する。
完全な解析には失敗・拒否summary、時間統計、理由別fallback、diagnostic・retryデータが含まれる。

raw benchmark JSONLはコミットしない。原本のhashとartifact IDはmanifestに残し、取得済み原本は
非公開の作業cacheに保持する。ホスト上のartifactには保持期限があり、コミットしたsummaryはraw原本の
代わりではない。auditの完了とsolverの成功は区別する。共有VMの観測値は論文の期待計算量や
専用マシンでの性能を確立しない。

`main/summaries.json`は、既存の32件の`analysis.series`を読みやすく取り出したものです。
時間統計、操作数・counter、fallbackの合計・理由別集計と再試行を保持します。
長大な空でない領域別`fallback.records`だけを省略して明示し、完全版は可逆圧縮の
アーカイブに保持します。ハッシュは`main/data-manifest.json`に記録し、統計を再計算していません。
