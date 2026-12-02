# P8派生分析归档

[English](README.md) | [日本語](README.ja.md) | **简体中文**

`pilot/` 与 `main/` 是不同cohort，分析在GitHub Actions上计算。
打包时未重新计算fit。参见[结果报告](../../../../docs/reports/p8-results.zh-CN.md)和
[主实验注册协议](../../../../docs/design/p8-protocol.zh-CN.md)。

每个目录的 `data-manifest.json` 记录提供方artifact ID、ZIP digest、所有已下载member的hash，
以及原始 `analysis.json` 的字节数和SHA256。按 `analysis.parts` 顺序连接文件，再进行gzip解压，
即可逐字节恢复原JSON。`fits.json` 是原始 `fits` 对象，仅规范JSON空白。
inventory和provenance保留原始字节，Git属性禁用换行转换。完整分析保留failure/refusal summary、
时间统计、按原因区分的fallback，以及diagnostic/retry数据。

不提交raw benchmark JSONL。manifest保留其原始hash与artifact标识，下载的原件保存在私有工作cache。
托管artifact有保留期限；已提交summary不能替代raw数据归档。audit完整与solver成功是不同属性。
共享VM观测不能确立论文的期望界或专用机器性能。

`main/summaries.json`直接提取既有的32个`analysis.series`，便于阅读时间统计、
操作数/counter、fallback总量/逐原因汇总和重试数据。仅省略并明确标记冗长的非空
逐区域`fallback.records`列表，完整列表仍保存在无损压缩归档中。哈希记录在
`main/data-manifest.json`，没有重新计算任何统计量。
