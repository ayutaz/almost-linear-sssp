# 標準解析の出力

[English](README.md) | **日本語** | [简体中文](README.zh-CN.md)

解析専用の[run 46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251)、attempt 1、ソース`de5ef23119964345ef75ea0ceb362b5e563aa913`の全計算結果です。計測元はソース`2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c` / run 46740690109 / attempt 1です。元の32台帳と検証済みバイナリのhashが一致しました。配布処理のためにローカルでベンチマーク、当てはめ、bootstrap、図を再計算していません。

`manifest.json`の形式は`standard-csv-package-v1`です。CSV6件はそのまま、332593311バイトのscaling_fit.csvは決定的なgzipの独立した64個のバイト片に保存しています。片はCSVの独立行ではありません。manifest順に展開したバイトを連結してからCSVとして読みます。列、行、拒否、空欄、引用符内の改行をすべて保持しています。保存ファイルは各5MiB以下で、圧縮後hash・offset・長さ・元の全体hash・論理CSV構造を独立検証した記録が`csv-integrity.json`です。gzipはmtime=0、元ファイル名の埋め込みなしです。

## ファイル

| 元CSV | データ行 | 列 | 元のバイト数 | 保存形式 |
|---|---:|---:|---:|---|
| `fallback.csv` | 1573 | 24 | 327905 | plain |
| `memory.csv` | 1557 | 12 | 188280 | plain |
| `ops.csv` | 1573 | 312 | 1367931 | plain |
| `scaling_fit.csv` | 141758 | 41 | 332593311 | byte-parts |
| `speedup.csv` | 2794 | 14 | 454072 | plain |
| `status.csv` | 3456 | 15 | 375438 | plain |
| `timing_summary.csv` | 6228 | 20 | 1395899 | plain |

`status.csv`の旧`jobs`列はwarm-upを含むJSONLレコード数です。プロセス件数は[cohort manifest](../cohort.json)を参照してください（試行・終了3456、完了3130、失敗326、除外64は別）。

`provenance.json`はActionsの元の解析出典で、workflow_runは計測runを指します。`delivery-provenance.json`は解析run・成果物と196メンバーすべてのhashを加えます。`gates.json`、`contract-review.json`、`quoted-rows.json`、`figure-review.json`に同一ソースの検証、独立エージェントの限定レビュー、引用した論理行、目視確認した元PNG2枚を記録します。`analysis-resource.txt`は再実行・解析パイプラインだけの資源量で、solverの性能ではありません。元PNGは121枚で、未選択の図の一部のラベル重なりは確認記録に残しています。

cohortのhashはGitに保存したLFのバイトを使います。WindowsではCRLFになる場合があるため、JSONの再直列化ではなくGit blobを比較してください。実際の統計・数値当てはめはActionsで実行しました。共有VMの探索的観測であり、専用機の性能や定理の証拠ではありません。

## 復元と検証

次のPythonをリポジトリ直下で実行します。新しい非公開cacheだけに書き、既存出力ファイルがあれば停止します。バイトの復元であり、統計解析ではありません。

```python
from pathlib import Path
import gzip, hashlib, json

package = Path("results/summary/standard/analysis")  # repository root
output = Path(".cache/restored-standard-analysis")
output.mkdir(parents=True, exist_ok=True)
manifest = json.loads((package / "manifest.json").read_text())
for entry in manifest["files"]:
    assert Path(entry["source"]).name == entry["source"]
    digest, length = hashlib.sha256(), 0
    pieces = entry["parts"] if entry["storage"] == "byte-parts" else [entry]
    with (output / entry["source"]).open("xb") as dest:  # refuses overwrite
        for piece in pieces:
            assert Path(piece["output"]).name == piece["output"]
            data = (package / piece["output"]).read_bytes()
            if entry["storage"] != "plain":
                assert len(data) == piece["compressed_bytes"]
                assert hashlib.sha256(data).hexdigest() == piece["compressed_sha256"]
                data = gzip.decompress(data)
            dest.write(data)
            digest.update(data)
            length += len(data)
    assert length == entry["original_bytes"]
    assert digest.hexdigest() == entry["original_sha256"]
print("All seven original CSV byte streams restored and verified.")
```
