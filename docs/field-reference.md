# 输出与字段结构参考

本文件是 [README](../README.md) 的附录，收录单文档 JSON 的字段结构、复核流水 JSONL 的记录格式，以及自动决策与人工修正之间的边界。目录布局与导出命令见 [README 的「输出」一节](../README.md#输出)。

## 单文档 JSON 与复核流水

单文档 JSON 的关键结构：

```json
{
  "schema_version": "1.0",
  "document_id": "D005",
  "doc_type": "BANK_STATEMENT",
  "doc_type_confidence": 0.99,
  "source": {"file_name": "D005.scan.pdf", "sha256": "...", "page_count": 3},
  "document_quality": {"parse_score": 0.9936, "ocr_mean_confidence": 0.9936, "photo_flags": [], "rectified_pages": 0, "preprocess": [], "warnings": []},
  "timing": {"parse_seconds": 2.14, "extract_seconds": 0.03, "total_seconds": 2.17, "seconds_per_page": 0.72},
  "fields": {
    "bs.account_name": {
      "value": "示例恒达商贸有限公司",
      "raw_text": "示例恒达商贸有限公司",
      "value_type": "string",
      "confidence": 0.99,
      "confidence_basis": "calibrated",
      "calibration_samples": 36,
      "decision": "accept",
      "extractor_id": "label_value:户名",
      "grounding": {
        "page": 1,
        "bbox": [119.68, 102.71, 219.91, 114.17],
        "bbox_norm": [0.201, 0.122, 0.3694, 0.1356],
        "block_id": "p1-l3",
        "char_span": [3, 13]
      },
      "validators": [],
      "review_reasons": []
    }
  },
  "validation_summary": {"hard_fail_count": 0, "warn_count": 0, "rules": []},
  "summary": {"field_count": 467, "accept_count": 467, "review_count": 0},
  "review_summary": {
    "auto_review_count": 0, "reviewed_count": 0, "reviewed_accept_count": 0,
    "reviewed_corrected_count": 0, "pending_review_count": 0, "correction_rate": 0.0
  }
}
```

`fields` 是路径到字段对象的映射。进入 `accept` 的前提是：置信度达到阈值、没有硬失败、有有效溯源坐标。

复核 JSONL 每条记录：

```json
{"document_id":"D001","field_path":"bl.company_name","original_value":"...","corrected_value":"...","action":"correct","reviewer":"local","timestamp":"2026-10-24T14:20:00+08:00","auto_decision":"review"}
```

自动决策与人工复核分开保存：单文档 JSON 和 `fields.csv` 只反映自动决策；`final/` 才包含 `review_status`（`reviewed_accept` / `reviewed_corrected`）与 `effective_value`，便于审计和下游消费。
