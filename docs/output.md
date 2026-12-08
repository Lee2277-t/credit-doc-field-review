# 输出与目录布局

本文件是 [README](../README.md) 的附录：运行目录、交付物与导出包的布局。

CSV 会将可能被电子表格当成公式执行的文本写为纯文本。完整字段值可在 JSON 中读取。

```text
inbox/                        界面上传的原始 PDF 与图片（按 SHA-256 去重，同名自动加 -2）
out/dev/                      示例数据（结构同下）
out/user/                     「我的资料」：界面导入后跑批的结果，document_id 取文件名
out/holdout/                  验收数据
  <文档>/<文档>.json          单文档结果（自动决策，保持不可变）
  summary.json                批量汇总（总体 / 按类型 / 按字段 / 人工复核统计 / 置信度口径 calibration）
  fields.csv                  全部字段扁平表，utf-8-sig，直接 Excel 打开
  review/<文档>.review.jsonl  人工复核流水（初始为空，随手工操作追加）
  final/<文档>/<文档>.json    应用复核后的最终结果
  final/final_fields.csv      含 effective_value、review_status、confidence_basis 的最终字段表
  final/final_summary.json    最终汇总（复核数、修正数、待复核数、置信度口径）
  final/查看结果.html         单文件离线网页版（`docpipe.report` 或 `--zip` 生成）
work/exports/<数据区>_<时间戳>.zip   界面「导出结果」或 `--zip` 生成的交付包
work/trash/<时间戳>/           界面「删除」退下来的原件 / 输出目录 / 解析与渲染缓存 / 复核流水，手工移回即可撤销
```

单文档 JSON、复核流水 JSONL 与最终交付文件的字段结构见 [field-reference.md](field-reference.md)。
