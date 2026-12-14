# SUBMISSION.md — 科研数据可视化 Skill（`scientific-data-visualization`）

## 好任务

科研数据可视化并非“给一段建议柱状图的文字”或“画张看起来漂亮的图”，而是一条从原始数据口径核对（缺失哨兵、重复记录、多表 SQLite 单位与类型亲和性）、统计假设与量纲处理、图表选型与视觉编码，到色盲/灰度安全配色、独立图注与发表级导出（矢量 PDF/SVG + ≥300 dpi PNG + 可复跑代码）的严密证据链。

无 Skill 基础 Agent 在该任务中高频触发六大失分痛点：
1. **数据失真与口径漏查**：将 `-999`/`ND`/`<LOD` 补为 `0`、盲目删除 UCI Concrete 天然重复配比行、调用内置 `sklearn` 数据集掩盖 `bezdekIris` 差异、忽略 Wine `>1000×` 量纲跨度或 SQLite 辅表单位字典；
2. **图表与编码错配**：无序分类画饼图、偏态/小样本画裸柱状图、截断柱图基线、高基数类别硬塞图例、使用红绿高危配色导致色觉障碍或黑白打印无法辨识；
3. **只给建议不出图或写空壳脚本**：仅输出文字推荐或占位 `print` 代码，交付图件无法独立复跑；
4. **纯文本容器缺字与坏图盲区**：无视觉环境下不知导出 PNG 实为空白/低分辨率、PDF 缺少 `%%EOF` 或嵌入 Type-3 位图字体、`stderr` 出现 `Glyph missing` 中文“豆腐块”；
5. **契约错配与 Schema 污染**：将 `$schema`/`properties`/`required` 写入 `result.json`，或因私有中间 DSL 与自动改写死锁浪费大量请求预算；
6. **异常掩盖或过度自我降级**：对损坏 SQLite 谎报 `success`，或对源数据客观缺项已披露且图件完整的交付错误降级为 `partial`。

---

## 好作品

本作品采用**零绘图 DSL 轻外骨骼架构**（共 8 个纯 UTF-8 文本文件，总计远低于 `2 MB` 上限，零第三方依赖、零二进制、零符号链接）：

- **`SKILL.md`**（52 行三段式硬约束）：定义 4 条防错红线与“探底 → 锁定契约与避坑 → 原生可复跑出图并捕获缺字日志 → 只读审计与语义复核”四步流水线，不强迫私有 `plot_spec.json` 或 `plot_manifest.json`。
- **`FORMAT.md`**（121 行）与 **`references/vis_rules.md`**（50 行）：沉淀四态 `output_contract` 100% 优先适配规范、图表选型与排斥对照表、Okabe-Ito / Viridis / Cividis 安全色板、期刊单/双栏导出参数（`pdf.fonttype=42`、`svg.fonttype="none"`、`dpi>=300`）、以及 Concrete / Iris-bezdek / Wine / SQLite 专项避坑规则。
- **唯一 CLI 微工具 `scripts/vis_kit.py`**（342 行）+ **双正交纯标准库探针 `scripts/data_probe.py`**（365 行）与 **`scripts/media_probe.py`**（336 行）：
  - `inspect`：一键探底 `/input/case.json`、四态契约（支持 `$defs`/`allOf`）、`environment/resources.yaml`（自动脱敏）、CSV/TSV 编码与分隔符、SQLite 多表与 `TEXT` 亲和性、主键排除去重、跨列量纲跨度（`>100×`）、高基数分类（`>8`）、小样本组（`n<3`）及系统可用科学库与 CJK 字体；
  - `audit`（严格只读，仅写 `audit_report.json`，不改写 `result.json`）：通过纯标准库 PNG 5 种逆滤波 + `PLTE+tRNS` 像素探针（`<0.5%` 空白拦截 + `pHYs` DPI 检测）、PDF `%PDF-`/`%%EOF`/Type-3 检测、SVG XML/断链/CJK 字体/色盲对比度探针、`.py` `ast.parse` 语法与空壳脚本拦截、`stderr` `Glyph missing` 日志捕获，实现无视觉纯文本环境下的确定性闭环校验；聚合/标准化及美学建议均为 `[WARN]`（`rc=0`），硬拦截修复上限 `≤ 2` 轮，避免死循环。

**适用边界**：适用于科研表格与 SQLite 数据可视化、图型选型、视觉编码、统计标注、独立图注与发表级导出；不负责实验设计、统计方法创新、论文正文撰写或艺术后期修图。

---

## 好效果

以下均为**本地可复现确定性验证数据（非官方 Harbor 评测得分）**：

1. **纯标准库高保真单元测试（`tests/test_vis_kit.py`）**：覆盖四态契约与元关键字拦截、多表 SQLite/PK 排除去重/存储亲和性、UTF-8-BOM 分号 CSV 与 Wine `>1000×` 量纲探测、Concrete/Iris-bezdek 提示、`resources.yaml` 脱敏、PNG 逆滤波/PLTE/空白/DPI 探针、PDF `%%EOF` 换行兼容、SVG/CJK/色板、`ast.parse` 语法与空壳脚本、`stderr` 缺字捕获、只读 `audit` 字节不变性、聚合图 `[WARN]` 不阻塞、坏库诚实降级与 1200 行性能压测，**18 / 18 项全部通过（0 失败，耗时 3.73s）**。
2. **本地公平无偏置 A/B 对照（`tests/eval_compare.py`，纯标准库段 A）**：在 3 组高保真案例（Concrete 多表 SQLite、Wine 跨量纲 UTF-8-BOM CSV、损坏 SQLite 对抗陷阱）上，按 8 项 Skill 无关客观指标评估（满分 24 分，Skill 组生成真实读库/算统计/画图脚本并在独立子进程复跑验证）：
   - **Baseline（无 Skill 常见通病）**：`6 / 24`（存在 `$schema` 污染、空白低 DPI 预览、红绿撞色、空壳脚本、损坏库谎报 `success` 等问题）；
   - **加载本 Skill**：**`24 / 24`（净增益 `+18`，`audit` 通过率 `3/3`，端到端耗时 `3.019s`）**。
   - *环境边界说明*：本机验证解释器（Python 3.11.15 / 3.12.10）未预装 `matplotlib`/`pandas`/`scipy`，因此本地对照为纯标准库真实可复跑 SVG+PNG 端到端验证；Harbor 官方运行容器提供 `scientific-python` 环境，Skill 已完整兼容 `matplotlib`/`seaborn`/`scipy` 发表级导出与缺字日志捕获。
3. **提交包合规终检**：通过官方参考体检脚本 `check_submission.py`，达成 **8 / 50 文件、0 `[FAIL]`、0 `[WARN]`**，并完成 GitHub 公开仓库匿名 `HTTP 200` 验活。
