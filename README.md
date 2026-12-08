# 信贷资料字段复核台

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Latest release](https://img.shields.io/github/v/release/Lee2277-t/credit-doc-field-review?display_name=tag)](https://github.com/Lee2277-t/credit-doc-field-review/releases)

[![Tests](https://github.com/Lee2277-t/credit-doc-field-review/actions/workflows/tests.yml/badge.svg)](https://github.com/Lee2277-t/credit-doc-field-review/actions/workflows/tests.yml)

在 Windows 上本地抽取信贷资料里的字段。点击字段可以定位到原文，逐项确认或修正，再下载包含结果表、离线查看页和复核流水的 ZIP。

![使用合成营业执照演示字段回溯与复核](docs/review-demo.png)

## 这是什么

- 从文本层 PDF、扫描件和拍照图片里抽取 6 类信贷资料的字段，每个字段带页码与 bbox。
- 在复核台里点字段定位原文、逐项确认或修正；修正写入审计流水，不覆盖自动决策。
- 一键导出「结果表 + 离线查看页 + 复核流水」的 ZIP，识别、复核和导出都在本机运行。
- 公开版使用启发式评分，单用户、默认只监听回环地址；进入真实信贷业务前需要批量验证脱敏材料。详见[公开状态与许可](docs/status.md)。

## 适合谁

- 在 Windows 上做信贷资料录入、复核或抽检的个人与小团队。
- 需要离线、可审计、不依赖数据库或云服务的轻量工具的人。
- 想先用合成样本验证效果，再决定是否接入真实材料的使用者。

## 30 秒上手

安装 [Python 3.11](https://www.python.org/downloads/) 后，在项目根目录打开终端。

```bat
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m docpipe.synth --out samples
```

双击 `打开复核台.bat`。在「导入资料」中选择 `samples/dev/D001.pdf`，点击任意字段查看原文位置，完成修正后点「导出结果」。将 ZIP 解压后可直接打开 `查看结果.html`。

环境要求、自有资料流程、常用参数与导出细节见[环境与快速开始](docs/getting-started.md)。

## 常用命令或接口

```bat
python -m docpipe.serve --out out/user
python -m docpipe.run --input inbox --out out/user
python -m docpipe.report --out out/user
python -m docpipe.export --out out/user --zip
python -m docpipe.acceptance --out out/holdout --labels labels/holdout
python -m unittest discover -s tests -q
```

本地 HTTP 接口（只监听 `127.0.0.1`，非本机 Origin 的写请求一律 403）：

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/summary` | 当前数据区汇总 |
| POST | `/api/import?filename=x.png` | 上传单个文件（按文件头判定类型，`.zip` 解包后逐个入库） |
| POST | `/api/import/run` | 对 `inbox/` 跑完整流水线并切到「我的资料」 |
| POST | `/api/export` | 生成网页版 + ZIP，返回 `download` 与 `report` 路径 |
| GET | `/report` | 直接打开网页版结果 |
| POST | `/api/review/<id>` | 追加一条接受/修正记录 |

完整接口表、ZIP 结构与常用参数见[环境与快速开始](docs/getting-started.md#导出与接口)。

## 文档索引

| 文档 | 内容 |
| --- | --- |
| [公开状态与许可](docs/status.md) | 预览版边界、数据目录与许可条款 |
| [当前支持的资料类型](docs/supported-documents.md) | 6 类文档的字段与载体 |
| [环境与快速开始](docs/getting-started.md) | 环境、复核快捷键、示例数据与自有资料全流程 |
| [复核界面与结果网页版](docs/review-ui.md) | 复核台操作、网页版分组与体积降级 |
| [资料导入](docs/ingest.md) | 图片、ZIP 导入与回收目录保留策略 |
| [输出与目录布局](docs/output.md) | 运行目录、交付物与导出包布局 |
| [配置参考](docs/configuration.md) | `config/scenario.yaml` 各小节 |
| [回归状态与逐项实测记录](docs/measurements.md) | 评估结果、难例归因与各项契约记录 |
| [一键验收](docs/testing.md) | `docpipe.acceptance` 的 19 项检查 |
| [设计取舍与实现细节](docs/design-notes.md) | 解析、抽取、信任决策与预处理 |
| [输出与字段结构参考](docs/field-reference.md) | 单文档 JSON、复核 JSONL 与修正边界 |
| [已知限制](docs/limitations.md) | 合成样本、校准、表格与交付形态的边界 |
| [下一步](docs/roadmap.md) | 后续计划 |
| [SCENARIO.md](SCENARIO.md) | 流程与字段契约 |

## 许可

本项目自写代码按 [MIT](LICENSE) 发布；核心 PDF 引擎 PyMuPDF 为 AGPL-3.0，打包分发或对外服务时需遵守其条款（见[第三方组件](THIRD_PARTY_NOTICES.md)）。依赖安装需要联网，导入、识别、复核和导出在本机运行。
