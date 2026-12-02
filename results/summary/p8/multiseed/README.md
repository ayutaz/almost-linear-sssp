# P8 derived analysis archive

**English** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

`pilot/` and `main/` are separate cohorts. Their analysis was computed on GitHub Actions.
No fit was recomputed while packaging these files. See the [results report](../../../../docs/reports/p8-results.md)
and [registered main protocol](../../../../docs/design/p8-protocol.md).

In each directory, `data-manifest.json` records the provider artifact ID, ZIP digest,
every downloaded member hash, and the original `analysis.json` byte count and SHA256.
Concatenate its ordered `analysis.parts` files, then gzip-decompress to recover that
original JSON byte for byte. `fits.json` is its exact `fits` object with normalized JSON
whitespace. Inventories and provenance retain their original bytes; Git attributes disable
newline conversion. The complete analysis retains failure/refusal summaries, timing
statistics, per-reason fallback and diagnostic/retry data.

Raw benchmark JSONL is not committed. Its original hashes and artifact identities remain
in the manifests, with downloaded originals in the private working cache. Hosted artifacts
have a retention limit; these committed summaries do not replace the raw-data archive.
Audit completion and solver success are separate properties. Hosted-VM observations do
not establish the paper's expected bound or dedicated-machine performance.

`main/summaries.json` copies the existing 32 `analysis.series` summaries for convenient
reading: timing statistics, operation/counter data, fallback totals/by-reason aggregates
and retries. Only the verbose nonempty per-region `fallback.records` lists are omitted
from this projection and explicitly marked; the lossless archive retains all of them.
Its hash is in `main/data-manifest.json`. No statistic was recalculated.
