# 环境与快速开始

本文件是 [README](../README.md) 的附录：环境要求、复核快捷操作、示例数据与自有资料的完整流程，以及常用参数。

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
