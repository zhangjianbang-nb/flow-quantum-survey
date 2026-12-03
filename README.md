# 扩散、流与量子：生成建模 × 量子物理双向全景

> 一次同时覆盖 **AI for Quantum** 与 **Quantum for AI** 的文献调研：从随机量子化与扩散过程的定理级对应，到量子态生成、电路合成、纠错解码，再到量子硬件上的扩散/流模型与生成量子优势。

- **在线报告**：<https://zhangjianbang-nb.github.io/flow-quantum-survey/>
- **PDF（68 页 / 19 MB）**：[REPORT_QUANTUM.pdf](REPORT_QUANTUM.pdf)
- **单文件离线版（图片内嵌）**：[REPORT_QUANTUM_standalone.html](REPORT_QUANTUM_standalone.html)

## 内容规模

| 项目 | 数量 |
|---|---|
| arXiv 候选（27 组查询，去重后） | 461 |
| 深度解读（逐篇精读 + 结构化笔记 + 原文插图） | 39 |
| 速览（中文一句话 + venue 核验） | 138 |
| 论文原文插图（自动裁剪 + 人工抽检） | 76 |
| 术语表 | 37 |
| 领域综述正文 | 7 章（引言 + 理论根基 + AI for Quantum + Quantum for AI + 横向对比 + 开放问题 + 阅读路线 + 边界口径） |

四条主线：

- **T1 理论根基**：Parisi–Wu 随机量子化 ↔ 扩散过程、路径积分、薛定谔桥；
- **T2 量子态 / 波函数 / 层析**：神经量子态、变分蒙特卡洛、纯态流形 score matching、归一化流、Wigner 函数；
- **T3 电路合成 / 编译 / 纠错**：扩散生成门序列、DiffQEC、LDPC 解码、李群扩散；
- **T4 量子硬件上的生成模型**：QuDDPM、QGDM、量子流匹配单步采样、生成量子优势。

## 仓库结构

```
.
├── index.html                     # GitHub Pages 入口（响应式 + PDF 悬浮按钮）
├── REPORT_QUANTUM.html            # 打印版报告（A4 分页 CSS）
├── REPORT_QUANTUM.pdf             # 正式 PDF（68 页）
├── REPORT_QUANTUM_standalone.html # 单文件离线版（76 图 base64 内嵌）
├── figures/                       # 论文原文插图 + manifest.json
├── data/                          # 结构化数据：deep_final / quick_final / glossary / survey_body
├── notes/                         # 39 篇精读原始笔记
├── scripts/                       # 全流水线：检索 → 筛选 → 下载 → 裁图 → 笔记 → 构建 → 验收
└── README.md
```

论文 PDF 原件（`pdfs/`，135 MB）与验收用的页面接触表不入库；需要时按 `scripts/download_pdfs.py` 重新拉取。

## 复现

```bash
# 1. 重建 HTML / 站点入口 / 单文件版
python3 scripts/build_report.py
python3 scripts/build_site.py
# 2. 打印 PDF（需要 chromium）
chromium --headless --print-to-pdf=REPORT_QUANTUM.pdf --no-pdf-header-footer index.html
python3 scripts/build_site.py            # 更新 PDF 页数标签
python3 scripts/build_standalone.py
# 3. 程序化验收（21 项断言）
python3 scripts/verify_report.py
```

## 口径与边界

- 检索截止 **2026-12-03**；venue 以 arXiv comment / journal_ref 与官方页面为准，未能核实的一律标注「arXiv 预印本」。
- 评分为 1–10 的编辑判断（里程碑 ≥9、重要进展 8、扎实工作 7、早期探索 ≤6），不是引用量或会议录用结论。
- 插图均为论文原文 Figure 的自动裁剪，未做重绘；纯理论推导论文（1 篇）明确标注无插图。
- 报告不复现论文实验，结论以原文摘要、方法与结果表为准；已知偏差写在报告「边界与口径」章。
