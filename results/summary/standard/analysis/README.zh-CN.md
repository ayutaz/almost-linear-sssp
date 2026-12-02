# 标准分析输出

[English](README.md) | [日本語](README.ja.md) | **简体中文**

这是仅分析[run 46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251)、attempt 1、源码`de5ef23119964345ef75ea0ceb362b5e563aa913`的完整计算输出。测量来源仍是源码`2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c` / run 46740690109 / attempt 1。原32份清单及已检查二进制hash均匹配；交付时没有在本地重新执行基准、拟合、bootstrap或绘图。

`manifest.json`采用`standard-csv-package-v1`。六份CSV原样保存，332593311字节的scaling_fit.csv保存为64个独立确定性gzip字节片。片不是独立CSV行；按manifest顺序解压、连接字节后再解析CSV。全部列、行、拒绝、空字段及引号内换行均保留。每个存储文件不超过5MiB；压缩hash、offset、长度、原文件整体hash及逻辑CSV结构的独立验证记录在`csv-integrity.json`。gzip使用mtime=0且不嵌入原文件名。

## 文件

| 原CSV | 数据行 | 列 | 原始字节 | 存储形式 |
|---|---:|---:|---:|---|
| `fallback.csv` | 1573 | 24 | 327905 | plain |
| `memory.csv` | 1557 | 12 | 188280 | plain |
| `ops.csv` | 1573 | 312 | 1367931 | plain |
| `scaling_fit.csv` | 141758 | 41 | 332593311 | byte-parts |
| `speedup.csv` | 2794 | 14 | 454072 | plain |
| `status.csv` | 3456 | 15 | 375438 | plain |
| `timing_summary.csv` | 6228 | 20 | 1395899 | plain |

`status.csv`的旧`jobs`列计算含warm-up的JSONL记录数。进程计数请使用[cohort manifest](../cohort.json)：3456已尝试并结束、3130完整、326失败，64项排除另计。

`provenance.json`是Actions原始分析来源，其workflow_run指测量run。`delivery-provenance.json`补充分析run、工件及全部196个成员hash。`gates.json`、`contract-review.json`、`quoted-rows.json`、`figure-review.json`保留同一源码的检查、独立智能体有限范围评审、引用逻辑行及目视检查的两张原PNG。`analysis-resource.txt`只测量重放/分析管线资源，不是solver性能。原始PNG共121张，未选图中的部分标签重叠已记录。

cohort的hash使用Git中提交的LF字节。Windows检出可能变成CRLF，应比较Git blob而非重新序列化JSON。实际统计及全部数值拟合在Actions执行；这些是共享VM探索观察，不代表专用机器性能或定理证据。

## 恢复与验证

在仓库根目录运行以下Python；仅写入新的私有cache，遇到既有输出文件即停止。这是字节恢复，不是统计分析。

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
