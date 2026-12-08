# 资料导入

本文件是 [README](../README.md) 的附录：图片资料与 ZIP 压缩包的导入、校验，以及回收目录的保留策略。

手机拍的照片、截图、扫描图都能直接导：一张图片 = 一份单页文档，整页走 RapidOCR，字段 bbox 来自 OCR 行框，与 PDF 共用同一套溯源、置信度、复核与导出逻辑。

- 类型按**文件头字节**判定，不信扩展名也不信浏览器给的 MIME：PNG 改名成 `x.pdf` 会以 `x.png` 落盘；不在 `ingest.allowed_suffixes` 里的（如 `.heic`）和认不出文件头的（纯文本、只传了一半）都会被拒并给出中文提示。
- 图片先按 EXIF 转正，再等比缩到 `ingest.image_max_side`（默认 2600 px）以内，缓存成 `work/render/images/<sha256>.png` 交给解析层；WEBP / GIF 这类 MuPDF 读不动的格式靠这一步归一化，同一张图重复导入不会重复缩放。
- 多页文档：`ingest.multiframe_suffixes`（默认 `tif / tiff`）里的格式把每一帧当作一页 —— 扫描仪出的两页 TIFF 就是两份字段齐全的第 1 页 / 第 2 页，缓存改成多页 PDF；动图（gif / webp）的后续帧是动画不是续页，只取第一帧。
- 加新类型只改两处配置：`ingest.allowed_suffixes` 和 `docpipe.importer.SIGNATURES`；前端的文件选择过滤用的是服务端下发的同一份列表。

拍照矫正（去倾斜 / 透视拉正）、送 OCR 前的印章淡化、反光带压制、手指遮挡标记与成像质量判废的实现细节见 [design-notes.md](design-notes.md)。

**ZIP 直接导入。** 「导入资料」支持 `.zip`（按文件头判定，不看扩展名）。压缩包解开后逐个成员按自己的文件头识别类型，认不出的（`.xlsx`、纯文本、隐藏文件 `._xxx`）跳过并计数；成功后提示里写明解出几份、跳过几份、重复几份。压缩包本身不留进 `inbox/`。

- 只保留成员的**文件名本身**（`Path(name).name`），`../`、绝对路径、多层目录在解压时就已经被拍平，写不到 `inbox/` 以外——验收里放了一个 `越界.png` 成员，落盘后仍只在收件箱里。
- 三道闸：`ingest.zip_max_entries`（默认 200 个条目，超了整包拒绝）、`ingest.zip_max_total_mb`（默认 500 MB 声明总量）、`ingest.zip_max_ratio`（默认 40 倍膨胀比，超过即判定为异常压缩包并中止）；单个条目超过 `ui.max_upload_mb` 只跳过。`ingest.zip_allowed: false` 可整块关掉。
- 空压缩包、坏压缩包、全是不可导入文件的压缩包都会给出中文原因，不会留下半份数据。

**回收目录的保留策略。** 删除资料时，原件、输出目录、解析/渲染缓存、复核流水一起移进 `work/trash/<时间戳>/`。每次删除后按 `ui.trash_keep_runs`（默认保留最近 20 次）和 `ui.trash_keep_days`（默认 30 天）清理更早的回收目录——两个条件都要满足才留，清理了几个会写在删除成功的提示里（`pruned` 字段也在 `POST /api/document/<id>/remove` 的返回里）。`ui.trash_prune: false` 可完全关闭自动清理，那就需要自己定期清空；无论开不开自动清理，移回去都是撤销删除的方式。
