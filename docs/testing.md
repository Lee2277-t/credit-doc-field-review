# 一键验收

本文件是 [README](../README.md) 的附录：`docpipe.acceptance` 的验收范围、报告位置与失败行为。

```bat
python -m docpipe.acceptance --out out/holdout --labels labels/holdout
```

验收依次检查输出与字段 schema、`accept` 字段的 page + bbox、各项门槛、复核服务/导出/交付包的临时副本闭环、图片与 ZIP 入库、拍照与表格异常夹具、页级分辨率门，以及小样本判决、交付痕迹、人工修正对账、坐标、风险档阈值与阶段门槛共 19 项契约；逐项清单见 [measurements.md](measurements.md#一键验收的逐项检查)。

全部通过时退出码为 0，报告写入 `work/eval/acceptance_<数据区>.json`；失败时逐项列出 `[FAIL]` 并以退出码 1 结束。验收不会修改真实的 `out/` 数据。
