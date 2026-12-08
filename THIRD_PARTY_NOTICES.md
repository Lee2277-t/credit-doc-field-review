# 第三方组件与许可（Third-Party Notices）

本仓库自写代码以 **MIT** 发布，全文见 [LICENSE](LICENSE)。
核心 PDF 解析依赖 PyMuPDF（AGPL-3.0 或 Artifex 商业授权，双许可），因此把本工具与 PyMuPDF 一起分发（含便携包、对外提供服务）时，整体仍须遵守 AGPL-3.0；只分发本仓库自写代码、由使用者自行安装 PyMuPDF 时，自写代码部分适用 MIT。

```
提取文字工具（离线信贷资料结构化引擎）
Copyright (C) 2026 提取文字工具 contributors

本仓库自写代码为 MIT 许可（见 LICENSE）。PyMuPDF 及其衍生部分按 AGPL-3.0 分发，
其许可与源码获取方式见下文「直接依赖」与「关于 PyMuPDF 的特别提示」。
```

## 直接依赖（版本为本仓库测试所用版本）

| 组件 | 版本 | 许可证 | 说明 |
|---|---|---|---|
| PyMuPDF | 2.0 | AGPL-3.0 或 Artifex 商业授权（双许可） | PDF 渲染、文本/坐标提取。决定了打包分发时整体的许可证。不适用 AGPL 的场景需向 Artifex 购买商业授权后替换。 |
| pdfplumber | 0.11.10 | MIT | 表格线框与单元格结构（第二条表格通路）。 |
| rapidocr | 3.10.0 | Apache-2.0 | 扫描件 OCR（默认 ONNX Runtime + PP-OCRv6 small）。包内自带 PP-OCRv6 ONNX 模型，代码与模型均以 Apache-2.0 分发，模型权重的上游版权归 Baidu / PaddleOCR，见包内 `MODEL_LICENSES.md`。 |
| onnxruntime | 1.31.0 | MIT | OCR 推理运行时。 |
| opencv-python | 5.0.0.93 | Apache-2.0 | 图像预处理（去倾斜、透视矫正、去反光、CLAHE）。 |
| opencv-python-headless | 5.0.0.93 | Apache-2.0 | rapidocr 3.x 声明的 OpenCV 依赖；与上一行同版本，避免 cv2 被解析器换成别的版本。 |
| numpy | 2.4.6 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | 数值计算。 |
| PyYAML | 6.0.3 | MIT | 读取 `config/scenario.yaml`。 |
| scikit-learn | 1.9.1 | BSD-3-Clause | 置信度校准（logistic + isotonic）。 |
| Pillow | 12.2.0 | MIT-CMU | 图片解码与结果页素材处理。 |

安装：`pip install -r requirements.txt`（已锁定到上表版本，Python 3.11.9 实测）。
各许可证全文随对应发行包分发，可在 `pip show -f <包名>` 指向的目录中找到。

## 关于 PyMuPDF 的特别提示

- 本仓库自写代码是 MIT，但**与 PyMuPDF 组合后的整体**在分发时仍须遵守 AGPL-3.0：对外提供服务时按第 13 条提供完整对应源码，闭源分发需购买 Artifex 商业授权。
- 如果所在组织禁止 AGPL，也可以替换 PDF 引擎后继续使用本仓库自写代码（MIT 部分不受影响）。

## 关于合成语料与模型产物

- 公开演示使用生成脚本创建的虚构样本与标注。
- 本地输入、解析缓存、评估与校准产物可能包含从使用者资料派生的数据，均由 Git 忽略（见 `.gitignore`）。

## 借鉴说明

设计思路参考过若干开源工具与业界资料的公开说法（版面分块、跨页表格续接、校准与验收分层），
但**未复制粘贴任何第三方项目的源代码或文档正文**；全部实现、测试与文档均为本项目自行编写。
