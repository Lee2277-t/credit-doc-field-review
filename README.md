# 信贷资料字段复核台

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Latest release](https://img.shields.io/github/v/release/Lee2277-t/credit-doc-field-review?display_name=tag)](https://github.com/Lee2277-t/credit-doc-field-review/releases)

[![Tests](https://github.com/Lee2277-t/credit-doc-field-review/actions/workflows/tests.yml/badge.svg)](https://github.com/Lee2277-t/credit-doc-field-review/actions/workflows/tests.yml)

在 Windows 上本地抽取信贷资料里的字段。点击字段可以定位到原文，逐项确认或修正，再下载包含结果表、离线查看页和复核流水的 ZIP。

## 目录

- [快速体验](#快速体验) · [公开状态与许可](#公开状态与许可) · [当前支持](#当前支持)
- [环境](#环境) · [快速开始](#快速开始) · [复核界面](#复核界面)
- [图片资料导入](#图片资料导入) · [压缩包导入与回收目录](#压缩包导入与回收目录)
- [输出](#输出) · [配置](#配置) · [一键验收](#一键验收)
- [已知限制](#已知限制) · [下一步](#下一步)
- 长文与参考：[回归状态与逐项实测记录](docs/measurements.md) · [设计取舍与实现细节](docs/design-notes.md) · [输出与字段结构参考](docs/field-reference.md) · [配置参考](docs/configuration.md)

## 快速体验

安装 [Python 3.11](https://www.python.org/downloads/) 后，在项目根目录打开终端。

```bat
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m docpipe.synth --out samples
```

双击 `打开复核台.bat`。在「导入资料」中选择 `samples/dev/D001.pdf`，点击任意字段查看原文位置，完成修正后点「导出结果」。将 ZIP 解压后可直接打开 `查看结果.html`。

![使用合成营业执照演示字段回溯与复核](docs/review-demo.png)

## 公开状态与许可

本项目自写代码按 [MIT](LICENSE) 发布；核心 PDF 引擎 PyMuPDF 为 AGPL-3.0，打包分发或对外服务时需遵守其条款（见[第三方组件](THIRD_PARTY_NOTICES.md)）。依赖安装需要联网，导入、识别、复核和导出在本机运行。

- 本机单用户预览版。复核台默认仅监听回环地址，面向本机操作。请勿对局域网或公网开放。
- 公开版默认使用未校准的启发式评分，分数用于排序。评估使用虚构的合成样本，进入真实信贷业务前仍需批量验证脱敏材料。
- 尽量先用合成样本试用。`inbox/` 保存原件，`out/` 与 `work/` 保存结果、缓存及复核记录。导出包可能内嵌原文页，只与有权限的接收人共享。上述目录、本地交接文档及常见资料格式均由 Git 忽略。

## 当前支持

| 文档类型 | 字段 | 载体 |
| --- | --- | --- |
| 营业执照 BUSINESS_LICENSE | 名称、USCC、法人、地址、经营范围、期限等 12 项 | 文本层 PDF / 扫描图 PDF / 图片 |
| 企业信用报告 CREDIT_REPORT_ENTERPRISE | 主体信息、查询信息、贷款账户统计等 15 项 | 文本层 PDF / 扫描图 PDF / 图片 |
| 银行流水 BANK_STATEMENT | 户名/账号/开户行/期间/期初期末余额 + 逐笔交易（支持「收支方向 + 交易金额」与「借方发生额 / 贷方发生额」两种版式） | 文本层 PDF / 扫描图 PDF（3 页）/ 图片（多页 TIFF 按页处理） |
| 利润表 INCOME_STATEMENT | 期间、营业收入、成本、利润、信用/资产减值损失、资产处置与公允价值变动收益、综合收益总额等 26 项 | 文本层 PDF（含年报「无项目表头、无框线、人民币百万元」版式）/ 扫描图 PDF / 图片 |
| 增值税发票 VAT_INVOICE | 发票号码、开票日期、购销方名称/税号、合计、税额、价税合计、合同、开票人 + 逐项明细 19 项 | 文本层 PDF / 扫描图 PDF / 图片（含二维码核对） |
| 海关进口增值税专用缴款书 CUSTOMS_VAT_PAYMENT | 缴款书号、填发日期、缴款单位、开户银行、收入机关、预算级次、收款国库、金额、报关单编号、完税价格/税率/税款明细等 25 项 | 文本层 PDF / 扫描图 PDF / 图片 |

脚本可以生成 20 份基础合成样本（dev 和 holdout 各 10 份）与 30 份可选诊断难例。样本中的企业、人名和账号均为虚构，每份 PDF 配有字段坐标标注。

能力清单：解析、抽取、校验、信任决策、拍照预处理、导入与导出各层的实现要点见 [docs/design-notes.md](docs/design-notes.md)。

## 环境

- Windows 10/11（已验证 Windows 10.0.26300）
- Python 3.11（已验证 3.11.9）
- 首次运行会加载 RapidOCR 自带的 ONNX 模型，全程不联网

```bat
cd /d <你的项目目录>\提取文字工具
pip install -r requirements.txt
set PYTHONIOENCODING=utf-8
```

`PYTHONIOENCODING=utf-8` 用于避免 Windows 控制台把中文指标打成乱码；结果以写出的 JSON 为准。

推荐使用独立环境：`py -3.11 -m venv .venv`，再执行 `.venv\Scripts\python.exe -m pip install -r requirements.txt`。安装依赖需要联网，安装完成后识别与复核全程离线。双击根目录的 `打开复核台.bat`，优先使用 `.venv`，按实际空闲端口打开浏览器；缺少依赖时显示安装命令。关闭服务窗口会停止复核台。已有主交付数据时仍打开原数据区，首次使用进入「我的资料」。

### 本地复核快捷操作

- `↑ / ↓` 切换可见字段，`N` 或「下一待复核」跳过已复核字段；有搜索条件时只在匹配项中导航。
- `E` 打开修正，`Enter` 保存修正，`Ctrl+Enter`（macOS 为 `Cmd+Enter`）保存修正或确认当前字段，`Esc` 取消修正，`/` 聚焦搜索。输入文字、输入法组合与导入弹窗不会触发导航快捷键。
- 搜索支持字段名、路径、原文、原值、人工修正值及中文复核原因，并显示匹配数量；修正时搜索不会清空未保存草稿或抢走搜索框焦点。
- 导入按文件显示上传状态；单个文件失败不阻断其余文件，成功文件照常解析，失败项保留供移除或重试。解析失败时保留已上传状态，重试不重复上传；解析阶段显示不定进度，不伪造 OCR 百分比。
- 保存复核时锁定重复提交及文档切换，每次确认仍独立写入原有审计台账，不改变自动判决和置信度。

## 快速开始

以下命令从项目根目录执行。已创建虚拟环境时，可先在命令提示符运行一行以使用其中的 Python。

```bat
call .venv\Scripts\activate.bat
set PYTHONIOENCODING=utf-8
```

### 重建合成语料并验收

```bat
python -m docpipe.synth --out samples
python -m docpipe.samplefreeze
python -m docpipe.run --input samples/dev --out out/dev
python -m docpipe.run --input samples/holdout --out out/holdout
python -m docpipe.acceptance --out out/holdout --labels labels/holdout
python -m unittest discover -s tests -q
```

样本生成会写入 `samples/` 和 `labels/`。默认使用 Windows 的宋体和黑体生成固定种子样本。冻结检查会校验 PDF、标注和版本摘要。当前合成开发集只有正例，公开版验收会逐字段核对启发式评分、评分来源和样本数。已有校准产物时，验收会核对该产物与交付评分。

如需单独生成评估报告，运行 `python -m docpipe.evaluate --pred out/holdout --labels labels/holdout`。难例诊断可另行运行 `python -m docpipe.hardset generate` 和 `python -m docpipe.hardset eval`。

### 只处理自己的资料（不跑示例数据）

```bat
cd /d <你的项目目录>\提取文字工具
set PYTHONIOENCODING=utf-8
python -m docpipe.serve --out out/user
```

打开终端打印的复核台地址 → 右上角「导入资料」→ 拖入或选择 PDF / 图片（可多选）→「开始导入」。原始文件保存在 `inbox/`，结果写入 `out/user/`，完成后界面自动打开第一份文档并开始复核。复核完点「导出结果」下载 ZIP；点「查看结果」直接在本机浏览器打开离线网页版结果（当前数据区还没有资料时，它会先告诉你下一步该做什么）。

命令行等价操作：

```bat
:: 把 PDF / 图片 放进 inbox\ 后直接跑批
python -m docpipe.run --input inbox --out out/user
:: 只生成离线网页版结果（out\user\final\查看结果.html）
python -m docpipe.report --out out/user
:: 复核结束后打包导出（查看结果.html + 怎么看.txt + final + review 流水 + manifest）
python -m docpipe.export --out out/user --zip
```

上传限制、工作区与数据目录都在 `config/scenario.yaml`：`ui.max_upload_mb`（默认 60 MB，仅本机回环地址可达）、`ui.workspaces`、`paths.inbox`、`paths.user_out`、`ingest.allowed_suffixes`、`ingest.image_max_side`。同名不同内容的文件自动改名为 `xxx-2.pdf`，内容完全相同的重复上传会被识别为 `duplicate` 并复用已有文件；文件名会被清洗掉路径穿越字符，中文文件名可用。

### 导出与接口

「导出结果」调用 `POST /api/export`，浏览器自动下载 `work/exports/<数据区>_<时间戳>.zip`，提示里同时给出网页版与压缩包的完整路径。ZIP 结构（前两项在第一层，双击即开）：

```text
查看结果.html              单文件离线网页版：分类、搜索、点字段定位原文、可打印成 PDF
怎么看.txt                 给非技术同事的一页说明（UTF-8 BOM，记事本直接可读）
final/<文档>/<文档>.json    应用人工修正后的最终结果（value + effective_value）
final/final_fields.csv      含 effective_value、review_status 的扁平表
final/final_summary.json    复核数、修正数、待复核数汇总
review/<文档>.review.jsonl   人工复核审计流水
export_manifest.json        来源目录、导出时间、文档数、字段数，外加成员清单：
                            member_count 声明条数 + members 逐条 name/bytes/sha256 + skipped_members 拒收原因
```

本地 HTTP 接口（只监听 `127.0.0.1`，非本机 Origin 的写请求一律 403）：

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/summary` | 当前数据区汇总 |
| GET / POST | `/api/workspaces`、`/api/workspace` | 列出/切换数据区 |
| POST | `/api/import?filename=x.png` | 上传单个文件（请求体为原始字节；类型按文件头判定，扩展名只作参考；`.zip` 解包后逐个入库） |
| POST | `/api/import/run` | 对 `inbox/` 跑完整流水线并切到「我的资料」 |
| POST | `/api/document/<id>/remove` | 下架一份资料（移入 `work/trash/`，返回回收路径与本次清理的旧回收目录） |
| POST | `/api/export` | 生成网页版 + ZIP，返回 `download` 与 `report` 路径 |
| GET | `/api/export/download/<name>.zip` | 下载 ZIP |
| GET | `/report`、`/api/report` | 直接打开网页版结果 / 返回结果文件信息（`?refresh=1` 强制重建） |
| GET | `/api/document/<id>`、`/api/page/<id>/<n>.png` | 文档 JSON 与页面渲染 |
| POST | `/api/review/<id>` | 追加一条接受/修正记录 |

复核完成后也可以在命令行单独生成最终交付物（不打包）：

```bat
python -m docpipe.export --out out/dev
:: 产物：out/dev/final/<文档>/<文档>.json、final_fields.csv、final_summary.json
```

### 常用参数与调试

```bat
python -m docpipe.serve --out out/holdout --port 8766
python -m docpipe.run --input samples/dev --out out/dev --force
python -m docpipe.export --out out/user --zip
python -m docpipe.report --out out/user
python -m docpipe.synth --out samples --seed 7
python -m docpipe.calibrate --split dev --probe
python -m docpipe.calibrate --split dev --augment --out work/calibration_augmented.json   # 探针对照用，必须自己指产物路径：不带 --out 会覆盖线上 work/calibration.json
python -m docpipe.hardset generate --per-kind 5
python -m docpipe.hardset eval --no-force
python -m docpipe.hardset sweep
python -m docpipe.hardset signals
python -m docpipe.parse --input samples/dev --out work/parsed --force
python -m unittest tests.test_core -q
```

## 复核界面

- 顶栏：数据区下拉（我的资料 / 示例数据 / 验收数据，带文档数）、「导入资料」（可选文件，也可「选择整个文件夹」或把文件夹直接拖进来）、「查看结果」、「导出结果」、当前文档下拉。
- 左侧：页面渲染（150 DPI），上一页/下一页、缩放、当前字段高亮框。
- 右侧：待复核 / 全部字段 / 已复核三个标签，支持按字段名、路径、值、原因码搜索。
- 交互：点字段跳页并居中高亮；点页面方框反查字段；上一项/下一项或 ↑↓ 切换；`确认通过` / `修正`；修正保存后自动跳到下一条待复核。有印章的页面会把章的位置用红色虚线圈出来（不吃点击、字段框照常压在上面），不用再在整页里凭肉眼找那枚章。
- 文档头显示自动待复核数、复核进度和已修正数；拍照资料额外给出「已自动拉正 N 页 / 透视拉平 N 页 / 印章淡化 N 页」和「照片偏糊、光线偏暗、只拍到部分页面…」等建议重拍标签。「我的资料」里还有一个「删除」按钮，把这份资料的原件与全部产物移进 `work/trash/`。
- 置信度后面带 `*` 的字段，数值只有排序意义（`confidence_basis` 不是 `calibrated`），悬浮与详情里写明来自校准还是启发式、校准样本多少条；跑批统计下方常驻一行置信度口径说明。
- 修正记录追加到 `out/<run>/review/<文档>.review.jsonl`，包含原值、修正值、复核人、时间戳和自动决策。
- 空数据区会显示导入引导，页面区不再占位；已复核但本次自动接受的历史记录仍保留在「已复核」标签里，作为审计痕迹。

## 结果网页版（给不看 JSON 的人）

`python -m docpipe.report --out out/dev` 或在界面点「查看结果」，都会在 `out/<数据区>/final/查看结果.html` 生成一个**自包含单文件**：CSS/JS 全内联，原文页以 JPEG 内嵌，双击就能看，断网也能看。

- 分类：左侧按资料类型分组（银行流水 / 营业执照 / 企业征信报告 / 利润表 / 增值税发票 / 海关缴款书），文档条目直接显示「待复核 N」或「已完成」。
- 分组：每份文档的字段按风险归入中文小节（主体与证件 / 日期与期间 / 金额与统计 / 其他信息），交易、利润与票据明细单独成表。
- 最终值优先：人工修正过的字段显示修正值，自动识别值以删除线保留在旁边；状态标签是「自动接受 / 待复核 / 人工确认 / 人工修正」。
- 可溯源：点任意字段行，右侧原文页会框出它的 bbox 并打上字段名标签。
- 可交付：顶部搜索 + 只看待复核/人工修正/人工已复核，右上角「打印 / 存 PDF」直接出纸质版。
- 体积自控：`report.max_size_mb` 是「双击即开」的上限。超了按 `report.degrade_ladder` 从轻到重逐级降级——先压 JPEG 质量，再减每份内嵌页数，最后才整个去掉原文页（字段与坐标一个不少），页面顶部会写明降到了哪一档。
- 全部规则来自 `config/scenario.yaml` 的 `report:`（文件名、标题、分组顺序、风险→分组映射、表格标题、内嵌 DPI/JPEG 质量/每文档页数上限、体积上限与降级阶梯），代码里不写死。`embed_pages: false` 可直接关掉内嵌页面把体积降到几十 KB。

## 图片资料导入

手机拍的照片、截图、扫描图都能直接导：一张图片 = 一份单页文档，整页走 RapidOCR，字段 bbox 来自 OCR 行框，与 PDF 共用同一套溯源、置信度、复核与导出逻辑。

- 类型按**文件头字节**判定，不信扩展名也不信浏览器给的 MIME：PNG 改名成 `x.pdf` 会以 `x.png` 落盘；不在 `ingest.allowed_suffixes` 里的（如 `.heic`）和认不出文件头的（纯文本、只传了一半）都会被拒并给出中文提示。
- 图片先按 EXIF 转正，再等比缩到 `ingest.image_max_side`（默认 2600 px）以内，缓存成 `work/render/images/<sha256>.png` 交给解析层；WEBP / GIF 这类 MuPDF 读不动的格式靠这一步归一化，同一张图重复导入不会重复缩放。
- 多页文档：`ingest.multiframe_suffixes`（默认 `tif / tiff`）里的格式把每一帧当作一页 —— 扫描仪出的两页 TIFF 就是两份字段齐全的第 1 页 / 第 2 页，缓存改成多页 PDF；动图（gif / webp）的后续帧是动画不是续页，只取第一帧。
- 加新类型只改两处配置：`ingest.allowed_suffixes` 和 `docpipe.importer.SIGNATURES`；前端的文件选择过滤用的是服务端下发的同一份列表。

拍照矫正（去倾斜 / 透视拉正）、送 OCR 前的印章淡化、反光带压制、手指遮挡标记与成像质量判废的实现细节见 [docs/design-notes.md](docs/design-notes.md)。

## 压缩包导入与回收目录

**ZIP 直接导入。** 「导入资料」支持 `.zip`（按文件头判定，不看扩展名）。压缩包解开后逐个成员按自己的文件头识别类型，认不出的（`.xlsx`、纯文本、隐藏文件 `._xxx`）跳过并计数；成功后提示里写明解出几份、跳过几份、重复几份。压缩包本身不留进 `inbox/`。

- 只保留成员的**文件名本身**（`Path(name).name`），`../`、绝对路径、多层目录在解压时就已经被拍平，写不到 `inbox/` 以外——验收里放了一个 `越界.png` 成员，落盘后仍只在收件箱里。
- 三道闸：`ingest.zip_max_entries`（默认 200 个条目，超了整包拒绝）、`ingest.zip_max_total_mb`（默认 500 MB 声明总量）、`ingest.zip_max_ratio`（默认 40 倍膨胀比，超过即判定为异常压缩包并中止）；单个条目超过 `ui.max_upload_mb` 只跳过。`ingest.zip_allowed: false` 可整块关掉。
- 空压缩包、坏压缩包、全是不可导入文件的压缩包都会给出中文原因，不会留下半份数据。

**回收目录的保留策略。** 删除资料时，原件、输出目录、解析/渲染缓存、复核流水一起移进 `work/trash/<时间戳>/`。每次删除后按 `ui.trash_keep_runs`（默认保留最近 20 次）和 `ui.trash_keep_days`（默认 30 天）清理更早的回收目录——两个条件都要满足才留，清理了几个会写在删除成功的提示里（`pruned` 字段也在 `POST /api/document/<id>/remove` 的返回里）。`ui.trash_prune: false` 可完全关闭自动清理，那就需要自己定期清空；无论开不开自动清理，移回去都是撤销删除的方式。

## 输出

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

单文档 JSON、复核流水 JSONL 与最终交付文件的字段结构见 [docs/field-reference.md](docs/field-reference.md)。

## 配置

所有 schema、阈值和规则都在 `config/scenario.yaml`，代码里没有硬编码的业务阈值。

`parsing` / `doc_types` / `fields` / `validation` / `thresholds` / `calibration` / `preprocess` / `acceptance` / `paths` / `ui` / `ingest` / `report` 各小节的逐条说明见 [docs/configuration.md](docs/configuration.md)。

## 回归状态与评估结果

公开版合成样本的自动接受率、难例集归因、双通路作证与编造率回查、表格结构度量、校准探针，以及各轮铁律审计的逐项实测记录，见 [docs/measurements.md](docs/measurements.md)。样本为虚构合成数据，结论不覆盖真实版式、真实扫描与拍照质量。

## 一键验收

```bat
python -m docpipe.acceptance --out out/holdout --labels labels/holdout
```

验收依次检查输出与字段 schema、`accept` 字段的 page + bbox、各项门槛、复核服务/导出/交付包的临时副本闭环、图片与 ZIP 入库、拍照与表格异常夹具、页级分辨率门，以及小样本判决、交付痕迹、人工修正对账、坐标、风险档阈值与阶段门槛共 19 项契约；逐项清单见 [docs/measurements.md](docs/measurements.md#一键验收的逐项检查)。

全部通过时退出码为 0，报告写入 `work/eval/acceptance_<数据区>.json`；失败时逐项列出 `[FAIL]` 并以退出码 1 结束。验收不会修改真实的 `out/` 数据。

## 已知限制

1. 样本是合成的，版式干净、字体统一。拍照夹具覆盖歪页（7° ±1.5°）、红章、拍糊、光照不均、反光带、手指压角六类，并进了 `docpipe.acceptance`；难例集另外覆盖复印噪点、JPEG 重度压缩、表格线断裂、折痕阴影、低分辨率、双栏排版（30 份），但仍是**合成退化**：真实扫描件的水印、屏幕翻拍摩尔纹、装订阴影、彩色底纹、手写批注还没有样本。低分辨率以前会静默出错（21.62% 已接受错误），现在由页级分辨率门兜住（整页强制复核），但门只按**有效采样密度**判定，水印/摩尔纹这类"像素够但内容被干扰"的退化仍然看不见；反光压制的增益与面积阈值也是按合成夹具定的，接真实照片时预期要调 `preprocess.enhance.highlight_*`。
2. **校准与 SCENARIO 6.2 仍有偏差**：已改为 `field_auto`（字段样本 ≥30 按字段分层，不足回退文档类型），但合成集里绝大多数表头字段样本 <30，实际仍走文档类型通路；"字段/风险分层 + 双通路一致解锁"要等真实样本量到位才能兑现。
3. 公开合成集的开发标注全部是正例。校准命令会拒绝拟合单一类别的样本。默认启发式分数只能排序。积累适量且有代表性的正负标注后，再评估是否能使用概率口径。
4. 跨页表格续接只覆盖"续页不重复表头、列位置与上一页一致"这一种情形。合并单元格、列错位与横向并框现在能检测并强制复核（`row_span` / `column_mismatch` / `column_merge` → `TABLE_ANOMALY`），但**不做自动还原**——并框只标出被并的两列，值原样保留，按几何比例拆列会被拒（拆错就是"看起来很确定的错值"）；跨页且换列序、多层表头、阅读顺序与栏位不一致的表格仍会漏。`column_merge` 靠"声明列中心 + 邻列本行为空"判定，列中心本身偏掉（表头就被读歪）或邻列刚好为空但并非并框时会漏报/误报，实际误报率只在难例集上验证过（0 触发），真实材料上的分布还没有样本。`parsing.layout` 版面块辅助默认关闭，需要在一页多表/复杂版式上显式开启并复验。
5. 复核修正通过 `docpipe.export` 进入最终交付物，但不会回写自动决策或 `fields.csv`，这是有意保留的审计边界。
6. 导入支持多选、拖拽、「选择整个文件夹 / 拖入文件夹」和 `.zip`（成员拍平、三道体积闸；不支持 `.rar` / `.7z` / 带密码的包）。删除走 `work/trash/` 回收，默认按「最近 20 次且 30 天内」自动清理，更早的会丢，误删只在自动清理前能移回去；资料没有重命名入口（重命名等于重新导入一份）。
7. 交付形态是「单文件离线网页 + CSV + JSON + 复核流水」打成的 ZIP，还没有数据库、Webhook、跨数据区合并导出；网页版超过 `report.max_size_mb` 会自动降级，降到"去掉原文页"那一档后只能回到复核界面看原文，几百份文档时单文件形态本身也需要换成"目录 + 分页"。
8. 拍照资料已进预处理：行文投影去倾斜、文档轮廓透视拉正、送 OCR 前压淡红蓝印章、反光带按"局部对比度塌陷 + 增益"压回可读、CLAHE/gamma 救逆光低对比度、糊/暗/反光/超倾斜/半页都出「建议重拍」标记，手指挡角出 `PHOTO_OCCLUSION`，印章压住字段直接进「待复核」。仍然做不到的是：骑缝章只到「半边/一角的残片被贴边门认出来、章框照样递给复核台」这一步，两页之间认出「这是同一枚章」仍未做（至今没有能把跨页同章证出来又零误报的判据）、弯曲或裁切不成四角的页面拉不平（只标记不硬拉）、手指与遮挡只标记不修补（那块像素没有信息，不猜）、反光带之外的整页泛白只提示重拍不做局部重打光、同一页拆成两张拍仍算两份资料、坐标是相对矫正后的流水线副本的（复核界面与网页版渲染的也是这一份，所以框不会偏，但把 `inbox/` 原图拿到别处叠加坐标会对不上）。
9. 解析器只接了 CPU 轻量栈。后端注册表已经做成（`docpipe/ocr.py`：`parsing.ocr_engine` 选引擎、未注册即报错、`null` 是不跑 OCR 的诊断基线），但**真后端目前只有 RapidOCR 一个**——Surya2 / PP-OCR 还没接，要先确认权重能离线随包分发；所以换引擎的收益现在只能量"完全没有 OCR"这一端。
10. 单份银行流水约 400+ 字段，10 份文档冷启动约 44–51 秒（第一次含 OCR 模型加载，随负载波动）。**并发实测过但没有收益**（串行 24.9 s vs 两进程 26.3 s），所以保持逐文档串行，见「批量导入的并发」（实测记录见 [docs/measurements.md](docs/measurements.md)）。
11. 复核界面是本机单人使用，不做登录、权限、多用户协作；写接口只校验 Origin 是否本机回环。
12. 增值税发票和海关缴款书已有抽取规则及合成夹具。两类均缺少大批量真实版式及校准样本。公开版会对这两类资料的启发式评分应用小样本上限，核心字段进入人工复核。发票二维码字段映射基于数电发票的固定位置，其他载荷格式需要复测。
13. 年报版式利润表的行回落只对**文本层**生效：扫描/拍照的年报页仍走 OCR 与表头锚点，读不出没有「项目」表头的利润表。金额列按年度列头右边缘定位，若「2024 年度」与金额分栏印刷、或多个年度列的右边缘间距小于 `column_tolerance`，会取不到或取错列（取错只会进复核，不会自动接受）。所有行回落字段一律复核，这是刻意的复核成本；`公司名称`、期间不从页眉标题推断，保持缺失。真实版式的覆盖仍需批量验证。
14. 企业征信报告的信息概要区只覆盖「未结清信贷及授信信息概要」的合计行：官方展示样式的「借贷交易 / 担保交易」是两个块，每块四组重复的「账户数 / 余额」且没有框线，现有 `tables` 引擎（按声明表头分列）认不出来，所以用 `header_matrix` 结构化定位——先找区段标题，再找「正常类 / 关注类 / 不良类 / 合计」表头序列，下一行必须是这四组子表头的精确重复，再向下找行标签「合计」且单元格数正好等于列数；任何一条对不上就整行弃权，不按比例也不看邻居。金额单位必须来自报告正文的说明文字（「金额类数据项单位均为万元」），没有这句就保留原数并带 `AMBIGUOUS_UNIT`；取到的值一律带 `MATRIX_FALLBACK` 复核。按账户逐条明细、逾期、查询、担保和公共记录等区域仍只覆盖已配置的标签字段。
15. OCR 检测器会整块漏掉孤立的单字符：dev 扫描件 D010 的「未结清贷款笔数：4」只识别出标签，右侧「4」在 150–400dpi 全页识别里都没有检测框（RapidOCR 的 DB 检测器对远离文字的单个字符有盲区）；同一块区域裁出来单独识别置信度 0.999，说明像素本身可读。当前行为是该必填字段以空值进复核，不是错值；暂不做局部裁片重识别（会给所有墨迹块再跑一次检测，误识别与耗时都未量化，若做必须带独立复核原因码接入）。

## 下一步

- 页级质量门已接入有效分辨率（`LOW_RESOLUTION`）。下一步补清晰度/表格线完整度这两个维度，并评估"整页复核"之外更细的档位（比如只复核高价值字段）；可选 OCR 后端已做成配置项（`parsing.ocr_engine` + `null` 基线，见「配置」），下一步是接第二个真后端并在难例集上与 `null` 基线一起 A/B。
- 把低分辨率难例的 172 项多余复核降下来：目前门只有"够/不够"两档，等样本量到位后可以用难例集与真实材料拟合一个按字段风险分级的分辨率档位，而不是整页一刀切。
- 扩充经过脱敏并获准使用的真实材料，按资料类型记录错接受率、复核率和版式失效，再评估校准。
- 补齐合并单元格、列错位与横向并框表格的续接，并把"续页识别"做成可配置的多种策略；并框目前只标记不拆，若要自动拆需要**可核对的证据**（如按 QR/合计金额回算、或两列各自的 `column_patterns` 双侧完整匹配），否则维持进复核。在更多一页多表/双栏版式上评估 `parsing.layout` 是否值得默认开启。
- 把最终导出接入下游系统（数据库 / API），并保留人工修正审计链。
- 按字段风险做分层阈值和抽样复核，把复核人力集中在高价值字段。

流程与字段契约见 [SCENARIO.md](SCENARIO.md)。
