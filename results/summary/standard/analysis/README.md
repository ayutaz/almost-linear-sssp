# Standard analysis outputs

**English** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

These are the complete computed outputs of analysis-only [run 46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251), attempt 1, source `de5ef23119964345ef75ea0ceb362b5e563aa913`. Measurements remain source `2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c` / run 46740690109 / attempt 1. All 32 original inventories and checked-binary hashes matched. No benchmark, fit, bootstrap or figure was recomputed locally during delivery.

`manifest.json` uses `standard-csv-package-v1`. Six CSVs are plain; the 332593311-byte scaling_fit.csv is stored in 64 independent deterministic gzip byte-parts. Parts are not standalone CSV rows: decompress in manifest order and concatenate bytes before parsing. All columns, rows, refusals, empty fields and quoted newlines are preserved. Each stored file is at most 5MiB; compressed hashes, offsets, lengths, whole original hashes and logical CSV structure were independently checked in `csv-integrity.json`. Gzip has mtime=0 and no embedded filename.

## Files

| Original CSV | Data rows | Columns | Original bytes | Storage |
|---|---:|---:|---:|---|
| `fallback.csv` | 1573 | 24 | 327905 | plain |
| `memory.csv` | 1557 | 12 | 188280 | plain |
| `ops.csv` | 1573 | 312 | 1367931 | plain |
| `scaling_fit.csv` | 141758 | 41 | 332593311 | byte-parts |
| `speedup.csv` | 2794 | 14 | 454072 | plain |
| `status.csv` | 3456 | 15 | 375438 | plain |
| `timing_summary.csv` | 6228 | 20 | 1395899 | plain |

`status.csv`'s legacy `jobs` column counts JSONL records, including warm-ups; use the [cohort manifest](../cohort.json) for process accounting (3456 attempted/finished, 3130 complete, 326 failed, 64 exclusions separate).

`provenance.json` is the original Actions analysis provenance; its workflow_run is the measurement run. `delivery-provenance.json` adds the analysis run/artifact and all 196 member hashes. `gates.json`, `contract-review.json`, `quoted-rows.json` and `figure-review.json` retain exact source gates, scoped independent-agent review, quoted logical rows and two reviewed original PNGs. `analysis-resource.txt` measures only the replay/analysis pipeline, not solver performance. Original PNG count:121; some unselected labels overlap, as documented in the figure review.

The cohort hash uses the committed Git/LF bytes. A Windows checkout may contain CRLF; compare the Git blob rather than reserializing JSON. Actual statistics and all numeric fits ran on Actions. These are exploratory shared-VM observations, not dedicated-machine performance or theorem evidence.

## Restore and verify

Run the following Python from the repository root. It writes only a new private cache directory and refuses existing output files. This is byte restoration, not statistical analysis.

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
