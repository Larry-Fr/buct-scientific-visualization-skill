# SUBMISSION.md — 科研数据可视化 Skill（`scientific-data-visualization`）

## 好任务

科研数据可视化并非“给一段建议柱状图的文字”或“画张看起来漂亮的图”，而是一条从原始数据口径核对（缺失哨兵、重复记录、多表 SQLite 单位与类型亲和性）、统计假设与量纲处理、图表选型与视觉编码，到色盲/灰度安全配色、独立图注与发表级导出（矢量 PDF/SVG + ≥300 dpi PNG + 可复跑代码）的严密证据链。

无 Skill 基础 Agent 在该任务中高频触发六大失分痛点：
1. **发表级导出与路径隐蔽失效**：实测真机无 Skill 对照组在 PDF 导出时遗漏 `pdf.fonttype=42` 导致嵌入不可投稿的 **Type3 位图字体**，并在 `output/result.json` 中误写 `output/fig...` 造成相对路径双重拼接（`output/output/...` 断链）；
2. **数据失真与口径漏查**：将 `-999`/`ND`/`<LOD` 补为 `0`、盲目删除 UCI Concrete 平行重复配比行、调用内置 `sklearn` 数据集掩盖 `bezdekIris` 差异、忽略 Wine `>1000×` 量纲跨度或 SQLite 辅表单位字典；
3. **图表与编码错配**：混杂核心变量（如池化龄期）、无序分类画饼图、偏态/小样本画裸柱状图、截断柱图基线、高基数类别硬塞图例或使用红绿高危配色；
4. **纯文本容器缺字与坏图盲区**：无视觉环境下不知导出 PNG 实为空白/低分辨率、PDF 缺少 `%%EOF` 或嵌入 Type3 字体、`stderr` 出现 `Glyph missing` 中文“豆腐块”；
5. **契约错配与 Schema 污染**：将 `$schema`/`properties`/`required` 写入 `result.json`，或因私有中间 DSL 与自动改写死锁浪费大量请求预算；
6. **异常掩盖或过度自我降级**：对损坏 SQLite 谎报 `success`，或对源数据客观缺项已披露且图件完整的交付错误降级为 `partial`。

---

## 好作品

本作品采用**零绘图 DSL 轻外骨骼架构**（共 8 个纯 UTF-8 文本文件，远低于 `50` 文件 / `2 MB` 上限，零第三方强依赖、零二进制、零符号链接）：

- **`SKILL.md`**（53 行三段式硬约束）：定义 4 条防错红线与“探底 → 锁定契约与避坑 → 单脚本原生可复跑出图并捕获缺字日志 → 只读审计与语义复核”四步流水线，不强迫私有 `plot_spec.json` 或 `plot_manifest.json`。
- **`FORMAT.md`**（121 行）与 **`references/vis_rules.md`**（50 行）：沉淀四态 `output_contract` 100% 优先适配规范、图表选型与排斥对照表、Okabe-Ito / Viridis / Cividis 安全色板、期刊栏宽与导出参数（`pdf.fonttype=42`、`svg.fonttype="none"`、`dpi>=300`）、统计标注防遮挡规范，以及 Concrete / Iris-bezdek / Wine / SQLite 专项避坑规则。
- **唯一 CLI 微工具 `scripts/vis_kit.py`**（352 行）+ **双正交探针 `scripts/data_probe.py`**（365 行）与 **`scripts/media_probe.py`**（350 行）：
  - `inspect`：一键探底 `/input/case.json`、四态契约（含 `$defs`/`allOf`）、`environment/resources.yaml`（自动脱敏）、CSV/TSV 多编码与分隔符、SQLite 多表与 `TEXT` 亲和性、主键排除去重、跨列量纲跨度（`>100×`）、高基数分类（`>8`）、小样本组（`n<3`，自动跳过字典辅表噪声）及系统可用科学库与 CJK 字体；
  - `audit`（严格只读，仅写 `audit_report.json`，不改写 `result.json`）：通过 PNG 像素探针（环境含 `PIL` 时自动加速，否则纯标准库 5 种逆滤波 + `PLTE+tRNS` 无缝回退；拦截 `<0.5%` 空白图并查 `pHYs` DPI）、PDF `%PDF-`/`%%EOF`/Type-3 检测、SVG XML/断链/CJK 字体/色盲对比度探针、`.py` `ast.parse` 语法与空壳脚本拦截、`stderr` `Glyph missing` 日志捕获，实现无视觉纯文本容器下的确定性闭环校验；启发式与美学建议均为 `[WARN]`（`rc=0`），硬拦截修复上限 `≤ 2` 轮。

**适用边界**：适用于科研表格与 SQLite 数据可视化、图型选型、视觉编码、统计标注、独立图注与发表级导出；不负责实验设计、统计方法创新、论文正文撰写或艺术后期修图。

---

## 好效果

以下严格区分**官方 Harbor 实测基线**与**本地独立同输入对照证据**（绝不混淆）：

### 1. 官方 Harbor 实测基线与 v2 针对性改进
- **v1 官方实测得分（`attempt_id=160725`）**：**`78.3333 / 100`**（`harbor_errors: 0`，`trace_factor: 1`，公开 GitHub 仓库匿名 `HTTP 200` 验活通过）。
- **v2 基于 6 次真机 A/B 模考的 4 项定向优化**：① `media_probe.py` 新增 `PIL` 可选加速通道（大尺寸 300 dpi PNG 审计提速近百倍，无 `PIL` 仍纯标准库回退）并过滤半透明浅色填充导致的 Okabe-Ito 灰度亮度假告警；② `vis_kit.py` 屏蔽 SQLite 字典辅表分组噪声、去除 Concrete 重复数硬编码文案并强制 UTF-8 标准输出；③ `SKILL.md` / `vis_rules.md` 引导合并单脚本一次性生成全部图件以压低调用步数，补充图内统计文字加白底框防压点与避免 `p = p <` 笔误；④ 补齐真实 Agent 公平对照证据。

### 2. 本地 3 案例 × 真机 Agent 公平 A/B 对照（独立隔离盲跑，非官方分）
在 3 套自建高保真案例（Concrete 200 行双表 SQLite、Iris-bezdek 150 行 UTF-8-BOM 分号 CSV、Wine 178 行 `>1000×` 跨量纲 + `n=2` + 全空列 CSV）上，用相同 DeepSeek Agent 在无 Skill 与加载本 Skill 下同输入独立盲跑，再以 `vis_kit.py audit` 统一交叉核验：

| 案例 | 无 Skill 真实基线（实测问题） | 加载本 Skill（实测表现） | 真实结构性增益 |
| :--- | :--- | :--- | :--- |
| 01 混凝土 SQLite | 2 份 PDF 全部落入 **Type3 位图字体**（漏 `pdf.fonttype=42`）；按配比等级分面池化了龄期混杂；缺样本量 `n` 标注 | **`audit rc=0`（0 err / 0 warn）**；2 份 PDF 全为 TrueType 嵌入 + 300 dpi PNG；正确按 5 龄期分面并完整记录 `change_records` | 消除不可投稿字体缺陷，图型精准对齐论文研究问题 |
| 02 鸢尾 bezdek CSV | `result.json` 写错 `output/output/...` 双重相对路径（`audit` 报 **8 项硬错**）；缺 `selection_rationale` 等元数据 | **`audit rc=0`（0 err）**；PDF/SVG/300 dpi PNG 全部合规，路径 100% 正确，0 缺字告警 | 彻底根治相对路径断链与契约元数据缺失 |
| 03 葡萄酒跨量纲 CSV | `result.json` 写错 `output/output/...` 路径（`audit` 报 **4 项硬错**）；单图拼盘、无审计兜底 | **`audit rc=0`（0 err）**；3 套专项图（Z-score 热图 + 独立量纲分面 + 排序水平条形图）+ `n=2` 原始点披露 | 复杂多变量/小样本/全空列场景交付规范可核验 |

*已知边界说明*：因为多了 `inspect` 与 `audit` 确定性护航步骤，有 Skill 组的本地总工具调用次数略高于无 Skill 组（v2 已在 `SKILL.md` 引导合并单脚本生成以压缩步数）；本地回归单测 **21 / 21 通过**，`check_submission.py --check-github` 达成 **8 / 50 文件、0 `[FAIL]`、0 `[WARN]`**。
