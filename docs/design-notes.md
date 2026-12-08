# 设计取舍与实现细节

本文件是 [README](../README.md) 的附录，收录能力清单、拍照预处理与解析链路的实现细节、模块目录结构，以及几轮「铁律审计」的设计取舍记录。

## 能力清单

- 解析：PyMuPDF 文本层 → 字符级坐标；扫描页与导入的图片整页走 OCR（CPU，默认后端 RapidOCR/onnxruntime，引擎名由 `parsing.ocr_engine` 选，注册表在 `docpipe/ocr.py`）；表格文本层用 pdfplumber，扫描表格用"表头锚点 + 行重建"；续页没有表头时按上一页的列中心自动续接（`engine: continuation`，记录 `continued_from`）。可选开启 `parsing.layout`，用 PyMuPDF 自带版面模型（离线，约 0.3 秒/页）把"表格块"先圈出来再找表头，一页两张表时互不污染；模型找不到表格块时整块回退到整页行为。表格可声明 `header_row_slack`（首行数据与表头框的印刷重叠容差）与 `column_patterns`：无竖线导致 OCR 把两列数字并成一框时，只有两侧都**完整匹配**各自模式才按比例拆开，否则保留原框并进复核。
- 发票二维码：`parsing.qr` 开启后用 OpenCV 本地解码（不联网），按 `doc_types.<TYPE>.qr.fields` 的索引从载荷取字段。二维码只做**补空与核对**：OCR 缺失时填入并标 `meta.source: qr`；与 OCR 不一致时保留 OCR 值、记录 `qr_conflict`，由 `V-QR-01` + `QR_CONFLICT` 强制复核。海关缴款书暂未声明二维码字段映射。
- 表格异常检测：跨行合并单元格、列错位片段、横向并框（一个框越过相邻声明列的中心而那一列在本行是空的）只检测、标记、进复核，绝不自动还原或按比例拆值。受影响行的字段带 `TABLE_ANOMALY` 原因码强制复核，异常没碰到的行不受影响；并框行还带 `meta.table_anomaly_columns`（被吃掉的是哪几列），复核界面直接写出「「对方户名」+「收支方向」被读成同一个框」。`parsing.table_anomaly` 控制三类信号的阈值与开关（`detect_column_merge` / `column_merge_slack`），`validation.review_on_table_anomaly` 控制是否强制复核。
- 页级分辨率门：解析时量出每页**实际带了多少像素**——PDF 页按嵌入图相对页面物理尺寸（1pt = 1/72 英寸）换算，图片导入的页面没有可靠纸张尺寸，按归一化后的像素数折算成 A4 上的等效 dpi。低于 `parsing.page_quality.min_effective_dpi` 的整页打 `LOW_RESOLUTION`，该页所有字段强制复核（开关 `validation.review_on_low_resolution`）。这条专门堵难例集暴露的失效模式：120dpi 的糊字放大到 300dpi 再 OCR，读错了照样给 0.99 置信度，字段级特征看不见。
- 抽取：配置驱动，支持 `label_value`、`label_region`、`regex`、`period_range`、`unit`、`header_matrix`、`table_cell`、`table_row`。`regex` 配了 `label` / `aliases` 时**只在包含该标签的行上匹配**，标签缺失就留空进复核，不会退化成"页面上任何一个同形字符串都算这个字段"；只有模式自身带锚点（例如价税合计的「（小写）￥」）的字段才写 `allow_unlabeled: true` 显式放行整页匹配。`label_region` 面向表格化票据：标签可跨框拆分、无冒号；`value_index` 取同一视觉行第 n 个值（合计/税额两列）；`allow_below` 取标签正下方堆叠的单元格值；`preserve_spaces` 保留分框间的空格（运输工具名）；`value_strip_prefix` / `strip_pattern` 去掉 No.、行号等前缀。表格列可声明 `optional_headers`（如流水的借方发生额/贷方发生额）：只参与表头识别与取数，不计入 `min_columns`，也不拉低模板覆盖率；`column_enum` 从「哪一列有金额」推出方向，`fallback_columns` + `signed_by_direction` 从同一列取金额并按方向补负号，符号是推出来的就带 `SIGN_INFERRED` 强制复核。两列同时有值时整行留空进复核，不猜。
- 年报版式利润表：公开年报的合并利润表常常没有「项目 / 本期金额 / 上期金额」表头，列头直接写「2024 年度 / 2023 年度」，整页无框线、金额右对齐、单位「人民币百万元」。`table.line_fallback` 先按年度列头找到金额列右边缘（被拆开的「2024」「年度」会按配置间距合并），再按行标签（保留「一、」「减：」「其中：」等前缀语义）取对齐的金额，单位按 1,000,000 折算成元。**这类行没有表头覆盖和框线证据，命中的字段一律带 `LINE_FALLBACK` 进复核，不自动接受**；扫描/拍照页不走这条路。
- 征信概要矩阵：官方企业信用报告的「未结清信贷及授信信息概要」没有框线，表头是「正常类 / 关注类 / 不良类 / 合计」四组重复的「账户数 / 余额」。`header_matrix` 按「区段标题 + 表头序列 + 子表头精确重复 + 行标签 + 单元格数正好等于列数」定位，一条证据不全就整行弃权；金额只认报告正文里的单位说明（「金额类数据项单位均为万元」），没有单位就保留原数并带 `AMBIGUOUS_UNIT`。这条路取到的字段带 `MATRIX_FALLBACK` 强制复核（开关 `validation.review_on_matrix_fallback`），配置在字段的 `fallback:` 下，标签行能取到时优先走标签，不受影响。
- 版式别名：营业执照的负责人栏按主体类型认「法定代表人 / 负责人 / 执行事务合伙人 / 经营者 / 投资人」，地址认「住所 / 经营场所 / 营业场所」，类型认「类型 / 企业类型 / 组成形式」——个体户与合伙企业的执照不会再整份判负责人缺失。
- 溯源：每个字段带页码与 bbox；坐标缺失、退化或越出页面时不会被自动接受。
- 校验：USCC 校验位、银行流水余额连续性（V-BS-01…07）、利润表恒等式（V-IS-01…04）、跨文档名称/USCC 一致性（V-X-01/02）；发票价税勾稽（V-VI-01…04：金额+税额=价税合计、行金额×税率=行税额、单价×数量=金额、明细合计=票面合计）；海关缴款书勾稽（V-CV-01…03：完税价格×税率=税款、行税款合计=票面合计、缴款书号与报关单编号一致）。通用编码格式由 `validation.code_patterns` 统一校验（`V-ID-08`）。
- 信任决策：logistic + isotonic 校准（`sample_grouping: field_auto`，字段样本 ≥30 按字段分层，不足回退文档类型），输出 `accept` / `review`，并给出结构化复核原因；硬性弃权原因码由 `hard_abstain_reasons` 配置。每个字段同时记录 `confidence_basis`（`calibrated` / `calibrated_low_samples` / `heuristic`）与样本数，界面、网页版、CSV、`summary.json` 都写清"这个数能不能当概率读"，样本不够的置信度一律带 `*` 只用于排序。
- 拍照资料预处理（`preprocess` 配置块，全部阈值可改）：投影profile 去倾斜 + 文档轮廓透视拉正（矫正只在生成"流水线用副本"时做一次，OCR、复核界面原文页、网页版看到的是同一张图，坐标不用重算）；送 OCR 前先用形态学定位的**局部印章掩码**淡化红/蓝印章——只改章体及压章笔画，章外的红色印字（如销售方税号）保留，不再整页通道取最大；跨页骑缝章只有半边或一角入画时整页彩色占比会掉到主门之下，另用「贴边残片门」只认贴到画幅边缘的色块（页内彩色小块照旧被拒），并把这条弱证据记成 `seal_edge_fragment`；CLAHE 补低对比度、gamma 提亮逆光（这两件整页改写各记 `contrast_lifted` / `brightness_lifted` 并随出参发到复核台与网页版——送去 OCR 的像素和页面上看到的原样不是同一张图，必须说一句话），并把成片反光带压回可读（判据是"局部对比度塌陷 + 该处纸面仍够亮且不带色"，按塌陷程度算增益，只拉伸被冲淡的像素，均匀打光的页面像素不动）；成像质量不过关（糊、暗、反光、倾斜超上限、至少两条边出框的"只拍到半页"、OCR 置信度低）打 `PHOTO_*` 标记，手指/物体挡住一块时打 `PHOTO_OCCLUSION`——遮挡只标记、不猜像素，界面与网页版显示"建议重拍"，印章压住字段直接进「待复核」。`inbox/` 里的原始照片不被改写。
- 批处理：逐文档 JSON + `summary.json` + `fields.csv` + 复核流水 JSONL，附解析/抽取耗时。
- 复核界面：零框架前端，缩放/翻页/字段搜索，上一项/下一项与方向键切换，点字段高亮原图位置，接受或修正后即时写盘。`TABLE_ANOMALY` 的原因码标签悬停会写出具体是哪几列被并成一框，字段详情里另有一行「并框：「甲列」+「乙列」被读成同一个框，值没有拆，请人工分列」。
- 自助导入：界面右上角「导入资料」支持多选/拖拽 PDF、图片（PNG / JPG / BMP / TIFF / GIF / WEBP）和 ZIP 压缩包，也可以点「选择整个文件夹」或直接把文件夹拖进来——浏览器递归展开后按 `ui.max_import_files` 限量，超出只跳过、不报错；原始文件只留在本机 `inbox/`，按 SHA-256 去重，处理结果写入 `out/user/`；顶栏「数据」下拉在「我的资料 / 示例数据 / 验收数据」之间切换。上传的文件类型按**文件头字节**判定，不看扩展名也不信任浏览器给的 MIME。
- 资料下架：「我的资料」里打开任意一份，标题右侧有「删除」按钮。原件、输出目录、解析缓存、渲染缓存和复核流水**一起移入 `work/trash/时间戳/`**（不做物理删除，误删把文件移回去即可），然后自动用剩下的资料重建 `out/user/`；收件箱空了则清空该数据区索引。回收目录按 `ui.trash_prune` / `trash_keep_runs` / `trash_keep_days` 自动保留最近若干次、若干天，清理了几个会在删除的提示里写明。示例数据与验收数据区由样本目录生成，界面拒绝在那里删除。
- 复核结果导出：`docpipe.export` 把人工修正合并成 `effective_value + review_status` 的最终 JSON/CSV，不覆盖自动决策；`docpipe.report` 另生成单文件离线网页 `查看结果.html`（按资料类型分类 + 风险小节 + 内嵌原文页 + 点字段定位坐标）；`export_zip` 把网页版、`怎么看.txt`、`final/`、`review/`、`export_manifest.json` 打成一个包，界面「导出结果」直接下载。
- 一键验收：`docpipe.acceptance` 校验输出契约、阶段门槛和复核 API 闭环，输出 PASS/FAIL 与 JSON 报告。
## 拍照资料预处理的实现细节

- 渲染与解析共用同一个入口 `docpipe.parse.open_document`，因此复核界面、结果网页内嵌页、坐标换算看到的是同一套几何，不会出现「框偏了」。
- 拍照矫正（`preprocess.geometry`）：先去倾斜——对二值化页面做行文投影 profile 方差搜索（`search_range_degrees` / `search_step_degrees`），峰值必须同时打赢「不旋转」(`min_skew_gain`) 和「中位数」(`min_projection_contrast`) 才转，超过 `max_deskew_degrees` 的属于「对着斜页拍」而不是「拍歪了」，只标记不硬转；再做透视拉正——Canny + 轮廓找到接近矩形的文档轮廓（`min_quad_area_ratio`、`min_corner_deviation_degrees`）且四角没贴边时用 `getPerspectiveTransform` 拉平，输出边长按 `warp_output_scale` 放大以免缩小重采样丢小字。矫正只发生在生成流水线副本这一步，OCR / 复核界面 / 网页版共用同一张图，坐标不需要重映射，`inbox/` 里的原件也不会被改写。
- 印章与光线（`preprocess.enhance`）：只有送 OCR 的那份像素会被改写——通道极差超过 `seal_chroma_threshold` 判为有色像素，占比落在 `min/max_colored_ratio` 之间才做「取通道最大值」，红公章 / 蓝转章变纸、深色墨迹保持不动，同时把色块连通域归并成 `seal_regions` 框；**跨页骑缝章只拍到半边或一角**时整页占比会掉到主门之下（实测四分之一章 ≈ 0.0028），此时走另一道门：占比在 `edge_seal_min_colored_ratio` 与 `min_colored_ratio` 之间只认**贴到画幅边缘**（`edge_seal_margin_ratio` 以内）的色块，页内彩色小块照旧被拒，认出来的这类残片额外记 `seal_edge_fragment`；页面翻拍偏暗（`min_median_brightness`）用 gamma 提亮，对比不足（`min_luma_range`）用 CLAHE 拉开——这两件是**整页**改写（CLAHE 还会把彩色并成灰度），所以各记 `contrast_lifted` / `brightness_lifted` 随文档出参发出：复核台页眉挂「对比度拉伸 / 暗页提亮 N 页」、单文件网页版有同名角标，说的是"送去 OCR 的那一份被拉过，你在页面上看到的仍是拍摄原样"。复核界面与网页版仍然显示原始照片，`seal_regions`（归一化框）随文档出参一起发给复核台，在那个页面上以红色虚线叠出章的位置，`seal_edge_fragment` 也一起发出——这类页的页眉挂「骑缝章残片 N 页」，贴边的章框角上写「骑缝残片」，让复核员一眼分清是残片还是整枚章；被印章压住的字段直接进「待复核」（`validation.review_on_seal_overlap` + `seal_overlap_ratio`）。
- 反光带压制（`highlight_suppression`）：闪光灯在纸上打出一片高光时，像素本身接近纸白，光靠亮度阈值分不出"纸"和"被冲淡的笔画"。这里的判据是**同一页内的局部对比度**：以 `highlight_local_window` 为窗口算灰度极差，极差塌到 `highlight_max_local_range` 以内、而该处纸面仍够亮（`highlight_min_luma`）且不带颜色（`highlight_max_chroma`）的像素才进候选，连通成面积在 `min/max_highlight_area_ratio` 之间的成片区域后，再按「本页纸面跨度 ÷ 该区域残余跨度」算出增益，只有 `highlight_min_gain` 以上的才当作反光带。压制方式是把该区域按 `gain`（上限 `highlight_max_gain`）往纸面拉回，用 `highlight_blur_sigma` 平滑的纸面基准做参照，只作用于候选像素；均匀打光的页面算出的残余跨度接近本页跨度，增益不够，一个像素都不会动。验收夹具里，同一条带子的 OCR 文本从 143 字恢复到 229 字（未被遮的原图 248 字），USCC、名称、法定代表人都能抽出来；页面只标 `highlight_suppressed` + 面积/增益，界面显示「反光压制 N 页」。
- 手指与遮挡标记（`preprocess.quality.occlusion_*`）：有色（色度 ≥ `occlusion_min_chroma`）、比本页纸面暗（`occlusion_min_darker`）、面积占比在 `occlusion_min/max_area_ratio`、按 `cv2.minAreaRect` 量最长边/最短边 ≥ `occlusion_min_aspect`（斜插进画面的手指用外接矩形量会量成方的）、且贴到画幅边缘 `occlusion_border_ratio` 以内的连通块，判定为遮挡并打 `PHOTO_OCCLUSION`。**只标记、不修补**：被挡住的那块像素本来就没有信息，猜出来比留白更危险，所以原图字节不变，只提示重拍。圆形红色印章不会被误判（长宽比不够），干净页与反光页也不会。
- 质量判废（`preprocess.quality`）：清晰度（拉直直方图后的 Laplacian 方差，避免用亮度冒充清晰度）、中位亮度、墨迹/纸张灰度区间、倾斜是否超出可修范围、文档轮廓是否贴边，产出 `PHOTO_BLUR / PHOTO_DARK / PHOTO_WASHED / PHOTO_SKEW_UNCORRECTED / PHOTO_PARTIAL`，再叠加 OCR 平均置信度下限的 `PHOTO_LOW_OCR`、上面的 `PHOTO_OCCLUSION`，以及页级分辨率门的 `LOW_RESOLUTION`（扫描件/照片导入都算，见[当前支持的资料类型](supported-documents.md)）。这些标记写进 `document_quality.photo_flags`，复核界面文档头和网页版显示成「照片偏糊 / 光线偏暗 / 疑似手指或物体遮挡 / 页面分辨率偏低 / 建议重拍」等中文提示，只提示不静默丢弃；`preprocess.enabled: false` 可整块关掉。
## 目录结构

```text
config/scenario.yaml    唯一的业务配置入口（schema、阈值、规则、路径、界面与工作区）
docpipe/
  synth.py              合成样本 + 精确标注生成
  parse.py              PDF/图片/OCR/表格解析，字符级坐标，跨页表格续接
  preprocess.py         拍照矫正（去倾斜/透视）、送 OCR 前压章补光、成像质量判废
  extract.py            配置驱动的字段抽取与表格重建
  trust.py              校准、校验规则、决策（含 field_auto 样本分组）
  calibrate.py          logistic + isotonic 校准训练（+ 复核台账折回样本池 --review，判决与产物对不上版的不折）
  run.py                批量流水线（JSON / summary / CSV / review 统计）
  importer.py           上传落盘、SHA-256 去重、收件箱跑批、资料下架（移入 work/trash/ 后重建数据区）
  reviews.py            复核 JSONL 的唯一读法：可用记录 + 原样读不出来的行计数，再进汇总
  export.py             合并人工修正，导出最终 JSON / CSV / 汇总 / ZIP
  report.py             单文件离线结果网页（中文分类 + 内嵌原文页 + 点字段定位）
  evaluate.py           字段准确率、决策混淆、错误分类、延迟、交易行匹配
  tablescore.py         表格结构独立度量（标注单元格 vs 检出单元格，只诊断、不进判决）
  hardset.py            难例集生成（6 类退化）与按退化归因评估；sweep 子命令扫 dpi × JPEG 质量 × 风险档
  acceptance.py         一键验收（契约 + 门槛 + 复核/导出闭环）
  configaudit.py        配置键审计：代码兜底默认值必须与出厂配置逐字一致（只诊断，判据即铁律「阈值可配置」）
  modelaudit.py         模型产物对账：逐格按产物独立重算 confidence、核特征同形同序 / isotonic 单调 / 样本口径（只读诊断，判据在 `calibration.artifact_contract`）
  doctypeaudit.py       文档类型接入契约审计：schema / 抽取器 / 表格模板 / 合成构建器 / 样本清单 / 跨文档路径逐类型对账（只读诊断，判据在 `evaluation.doc_type_contract`）
  riskcontract.py       SCENARIO §6.3 风险档阈值契约：八档阈值 / 全局下限 / `包含字段` 与配置和字段 schema 逐条对账（只读诊断，判据在 `evaluation.threshold_contract`）
  gatecontract.py       SCENARIO §1.3 / §10.3 成功定义与阶段门槛：五个门槛值、阶段表与 `acceptance` 配置逐条对账（只读诊断，判据在 `evaluation.gate_contract`）
  tablecross.py         表格第二条通路对账：pdfplumber 与 PyMuPDF 只比表框与行列数（只诊断、不参与取数，判据在 `parsing.table_crosspath`）
  clispec.py            命令面审计：SCENARIO §11 里写下的命令必须在真 parser 上解析得通、带值与否一致（只读契约与源码）
  offlineaudit.py       离线审计：源码与交付页面里不许出现出域入口（判据在 `security.offline`）
  deliveryaudit.py      交付痕迹审计：每一格必须带判决层的键、三层计数必须对得上、交付包成员清单必须与包内文件逐条一致、人工修正台账必须与成品逐格对得上、有值的格子必须带着人看的那两层画得出来的坐标、每一格「自动接受」必须能被出厂 `thresholds` 重新解释（判据在 `validation.delivery`）
  serve.py              本地复核界面服务（导入、导出、结果网页、数据区切换 API）
  web/                  前端静态文件（index.html / style.css / app.js）
samples/dev|holdout/    20 份干净合成 PDF
samples/hard/           30 份难例 PDF（6 类退化 × 5 份）
labels/dev|holdout/     字段级标注
labels/hard/            难例字段级标注
inbox/                  界面上传的原始 PDF 与图片
work/                   解析缓存、校准产物、评估与验收报告、页面渲染缓存、exports/ 交付包
out/dev|holdout|user/   批量输出（含 final/ 与 review/）
out/hard/               难例集输出（诊断用）
tests/                  核心契约单元测试
LICENSE                 MIT 全文（本项目许可证）
THIRD_PARTY_NOTICES.md  直接依赖的版本与许可证
.gitignore              公开树排除的目录（inbox/ out/ work/ samples/ labels/）
work/anchor_sync.py     锚点自检（唯一随仓库分发的 work/ 脚本）
```
## 铁律审计 XV：动作词汇表只能有一个主人

`config/scenario.yaml` 的 `validation.delivery` 声明了两张表——`review_state_pairs`（台账动作 → 成品里的复核状态）与 `value_changing_actions`（哪些动作有权把机器值换成人的值）。**声明归声明，执行归执行**：本轮实测到的是只有诊断工具 `docpipe/deliveryaudit.py` 读它们，其余各处都留着自己的字面量。先跑实证再决定改什么，量到的危害不是「界面不跟着变」，而是**两件事同时错**：

- 把改值动作换成 `amend`，写入侧 `serve.append_review` 照出厂词拒收（`action must be accept or correct`）；
- 绕过闸门把 `amend` 写进台账，导出层仍按出厂词把状态写成 `reviewed_corrected`、取值照旧，而审计把这条**合法的人工修正**报成 `value_changed_without_correction: 1`，附注「动作 correct 不在 value_changing_actions 里」。
- `docpipe/web/app.js` 里 `value_changing_actions` 出现 **0** 次、`"correct"` 出现 **8** 次。

也就是说：配置说能改的东西代码里改不动，真改动了又被判越权——指控落在签字的人身上，破的是词汇表。

**收口方式是单一主人，不是再加一盏灯。** 流水线只从 [docpipe/reviews.py:21](../docpipe/reviews.py#L21) 的 `action_vocab(config)` 取词汇表（`ACTION_DEFAULTS` [:13](../docpipe/reviews.py#L13) 与出厂 YAML 逐字相同），写入闸门、导出取值与状态、汇总计数、折池、报表拆分都拿它当依据；两个界面读不到 YAML，改由 `payload_vocab`（[:91](../docpipe/reviews.py#L91)）随 `/api/workspaces` 与单文件网页版的 `meta` 下发，界面各自只保留一处写着出厂值的兜底（[docpipe/web/app.js:62](../docpipe/web/app.js#L62)）并把动作词收进 `reviewWords()`。`deliveryaudit.DEFAULTS` **仍自带一份字面量**——审计员不该被被审代码牵着走，代价是要有一条三方逐字对齐的断言当灯（验收 `delivery.review_vocab_is_not_written_twice`）。

词汇表自己打架时（`value_changing_actions` 写了动作表里没有的词）：生产侧当场 `ValueError`，审计侧**不跟着崩**，而是记一条 `value_changing_action_unpaired`（[docpipe/deliveryaudit.py:304](../docpipe/deliveryaudit.py#L304)）——先把「该改的是这张表」说在人前面，否则每一条真改了值的记录都会被误报成越权。

顺带挖出两个同源缺陷，都不是「改名」本身：

1. `section.get(key) or DEFAULT` 把**配成空表**读成没配——操作者写 `value_changing_actions: []` 是在说「没有任何动作能换值」，代码却偷偷塞回出厂那一套。现在只在键缺失或写着 null 时退回出厂值。
2. 空表时 `corrected_state` 是 `None`，而 `field.get("review_status") == corrected_state` 会把**所有未复核**的格子（状态同样是 `None`）数成人工修正。导出、汇总、报表、`evaluate` 四处都有这个形状，已各自加上状态存在性判据。

**刻意没跟着改的三件事**：复核计数的**键名**（`reviewed_count` / `reviewed_corrected_count`）是 CSV 列、`final_summary` 与界面筛选的产物契约，改动作词时不改键名，只把它「数的是哪个状态」交给 `review_count_keys`；`evaluate.py` / `hardset.py` 里的布尔 `item["correct"]` 含义是「与标注一致」，与台账动作同名不同义，没有合并成一个概念；`app.js` 里 `field.decision === "accept"` 是机器判决词汇，不在本轮范围。

**验证**：完整改名（配对、改值动作、计数键一起换成 `amend`/`reviewed_amended`）后实测——写入侧收下 `amend`、拒收 `correct`，成品 `effective_value` 换成新值且状态为 `reviewed_amended`，汇总「修正 1」，审计 `problems=0 / mismatches=0`；出厂词对照腿一字不差复现旧行为。单测 +7 项 `ReviewVocabularyTests`、验收 +3 项（共 329 / 各 248 全绿）。按 prove-it 的牙口法把旧 bug 放回去（用一份「对配置聋」的 `action_vocab` 冒充硬编码），7 项里 5 项当场失败——另 2 项是出厂三方对齐与界面源码扫描，本就不该随行为翻面，不把它们算成「有牙」。复核台在本机内置浏览器实测：`/api/workspaces` 载荷带 `review_vocab`，两个按钮的 `data-action` 逐字等于载荷给的 `accept`/`correct`，点「确认通过」后台账落下 `action: "accept"`、toast「已确认通过」、进度 2 / 2（`window.innerWidth === 0`，只有 DOM 文本结论，没有像素结论）。

**同一形态的第二处：文档类型中文名**（铁律审计 XVI，2026-10-28）。`doc_types.*.label` 只写在配置里，单文件网页版一直读它，复核台却另抄了一份 `DOC_LABELS`——两边**已经漂开**：`CUSTOMS_VAT_PAYMENT` 配置写「海关进口增值税专用缴款书」、界面写成「海关进口增值税缴款书」；配置里没有的类型（`UNKNOWN`）在网页版上直接印英文码 `UNKNOWN`，只有界面里有中文名。收口照 XV 的同一套：`report.doc_type_labels(config)`（[docpipe/report.py:529](../docpipe/report.py#L529)）把配置的 label 与 `UNKNOWN_DOC_LABEL` 合成一张表、`doc_type_label` 改读它，`serve.workspace_payload`（[docpipe/serve.py:133](../docpipe/serve.py#L133)）以 `doc_type_labels` 随 `/api/workspaces` 下发，界面的 `docTypeLabel` 先读 `state.docLabels`、只在载荷没到的时候退回出厂兜底 `SHIPPED_DOC_LABELS`（[docpipe/web/app.js:4](../docpipe/web/app.js#L4)）。

**验证**：单测 +5 项 `DocTypeLabelTests`、验收 +4 项 `report.doc_type_labels_*` / `report.renaming_a_doc_type_label_moves_the_report`（共 329 / 各 248 全绿，dev 与 holdout 同样 245）。牙口按 prove-it 的 mutation 法分三处种：① 把界面兜底的「专用」删掉 → `test_the_console_fallback_is_the_config_verbatim` 与验收第一项红；② 把 `doc_type_labels` 从载荷里摘掉 → `test_renaming_a_label_moves_both_web_exits` 红（KeyError）；③ 把 `doc_type_label` 改成直接返回类型码 → 成品侧两项红、报出的正是 `BANK_STATEMENT` 之类的英文码。三处种完都按 bytes 还原、逐字节比对原文件。复核台在本机内置浏览器实测（`--out out/dev --port 8781`，不碰 8766/8768）：`state.docLabels` 由载荷填满、`docTypeLabel("CUSTOMS_VAT_PAYMENT")` 返回「海关进口增值税专用缴款书」、`docTypeLabel("UNKNOWN")` 返回「未知类型」，文档下拉逐条是中文（`window.innerWidth === 0`，只有 DOM/JS 结论，没有像素结论）。

**非人民币流水的金额也必须一起拦**（§4.4.1 的后半句，2026-10-28）。SCENARIO 写的是「第一版只自动接受 `CNY`；其他币种全部金额复核」，代码只做了前半句：`NON_CNY_CURRENCY` 只挂在 `bs.currency` 那一格上，美元流水的期初/期末余额、收支合计与每一笔交易金额仍然自动接受——币种被拦下了，金额却以人民币的名义交付。现在币种是整份流水的判决输入：新增 `statement_currency`（[docpipe/trust.py:1088](../docpipe/trust.py#L1088)）读 `bs.currency` 并用 `enums.currency` 归一（`人民币`/`RMB` 都算 CNY），读不到就返回 `None`、不按人民币兜底；`decide_field` 对所有 `risk=monetary` 字段一起判（[docpipe/trust.py:1150](../docpipe/trust.py#L1150)），非金额字段不受牵连。验收新增三项 `currency.*`（[docpipe/acceptance.py:3391](../docpipe/acceptance.py#L3391)），第三项在真实产物上做币种与金额判决的自洽扫描（dev/holdout 各 3 份流水、非人民币 0 条，`statements=3 non_cny=0` 写进 detail，不把空扫描说成通过）。

**验证**：单测 +6 项 `NonCnyStatementTests`、验收 +3 项（共 329 / 各 248 全绿）。牙口按 prove-it 种了三次：① 摘掉 monetary 分支 → 2 项单测红、`currency.non_cny_statement_reviews_every_amount` 红；② 判据改成「一律拦」→ `currency.cny_statement_leaves_amounts_alone` 红并列出被误拦的 5 个字段；③ 让 `statement_currency` 恒返回 `USD` → `currency.produced_statements_agree_with_their_currency_verdict` 红，报出 D004 的金额格没有复核理由。三次都按 bytes 还原并逐字节比对原文件。

**跨文档一致性现在是配置里的规则表**（铁律审计 XXI，2026-10-28）。SCENARIO §5.4 的 V-X-01…V-X-05 过去只是一张表：代码里只有一个 `CROSS_FIELD_IDS` 集合，V-X-03 写在里面却从来没有代码发出过，V-X-02「USCC 不一致」还打在名称字段上，契约那句「warn；不一致的字段全部复核」也没有实现——`warn` 只降分、不强制复核。现在规则表在 `cross_document.rules`（[config/scenario.yaml:1305](../config/scenario.yaml#L1305)），`validate_cross_document` 按主体归组（同名组比 USCC、同 USCC 组比公司名，单主体批次把没有 USCC 的流水与利润表并入），契约标了 review 的规则即使词是 `warn` 也强制复核；`enforced: false` 的三条（V-X-03 由 V-BS-05 承担、V-X-04 多主体无法归组、V-X-05 契约本身不做金额强校验）留在表里当可见的数据。

**验证**：单测 +7 项 `CrossDocumentContractTests`、验收 +6 项 `cross_document.*`（共 358 / 各 264 全绿）。语料上跨文档判决 0 命中（dev/holdout 各 10 份），产物与指标一字不动。

**解析层现在自己丢弃没有坐标的块**（铁律审计 XXII，2026-10-28）。SCENARIO §7.1 那句「没有坐标的解析结果直接丢弃并记 `GROUNDING_MISSING`」过去只在字段层执行：`_grounding_ok` 决定某一格要不要复核，页边容差还是 ±1 点硬编码；解析产物里既没有丢弃动作也没有记录，坏块原样留在 `lines`/`tables` 里，只有恰好抽到它的字段才会露头。现在 `grounding_problem`（[docpipe/parse.py:1753](../docpipe/parse.py#L1753)）按四种失效（页码缺失、bbox 缺失、宽高 ≤ 0、越出页面）判，`enforce_part_grounding` / `enforce_table_grounding` 在解析阶段丢弃并把每条记进 `page.grounding_dropped`，文档级计数随 `quality` 落盘、随 payload 与批量摘要两个出口发出；容差统一读 `parsing.grounding.tolerance_pt`（[config/scenario.yaml:45](../config/scenario.yaml#L45)），解析层与字段层共读同一个数。

**验证**：单测 +7 项 `GroundingContractTests`、验收 +3 项 `parse.*`（共 365 / 各 267 全绿）。实测 87 份缓存 / 134 页 / 5315 个单元格零几何违规、丢弃数为 0，所以产物与指标一字未动——买到的是「以后无坐标块会当场红」。
