---
name: scientific-data-visualization
description: 科研数据可视化 Skill（Research Data Visualization）。适用于 CSV/TSV/JSON/SQLite 科研数据集的口径核对、图表选型与反例解释、视觉编码映射、色盲与灰度安全配色、统计标注与独立图注生成、期刊栏宽与发表级矢量（PDF/SVG）及 300 dpi 位图导出、可复跑绘图代码交付与无视觉确定性审计。触发词：科研数据可视化、科研绘图、图表选择、视觉编码、发表级图表、色盲友好、误差棒、图注、PDF导出、matplotlib、scientific visualization、publication-ready plot。
---

# 科研数据可视化（Research Data Visualization）

## 一、核心防错红线

1. **严禁内置数据冒充输入或静默篡改**：必须现场读取 `/input/` 真实表与 SQLite 并记入 `sources`；禁调用 `sklearn`/`seaborn` 内置样本（尤其 `bezdekIris`）；严禁将 `NA`/`-999`/`ND`/`<LOD` 补 `0`，未读清指令前禁盲删 Concrete 重复配比行。
2. **零私有绘图 DSL，真实交付三件套**：禁止编写私有绘图 JSON DSL 或强制 `plot_manifest.json`；直接用原生 Python 绘图库产出磁盘真图（矢量 `.pdf`/`.svg` + `≥300 dpi` `.png` 预览）、独立可复跑 `.py` 脚本与完整独立图注。
3. **契约 100% 优先且零 Schema 污染**：`output_contract` 指定键名与结构优先于 `FORMAT.md` 默认回退；严禁向 `result.json` 写入 `$schema`/`properties`/`required`/`allOf` 等元关键字；`audit` 为只读校验，不改写 `result.json`。
4. **纯文本无视觉铁律与诚实状态**：严禁声称“肉眼查看了图片”，一切有效性以 `vis_kit.py audit` 与 `stderr` 日志为据；修复 `[ERROR]` 上限 `2` 轮；源数据客观缺项已披露且图件完整时仍标 `"success"`，遇真阻塞标 `"partial"`/`"needs_review"` 且不清空已有真图。

## 二、关键路径与状态对照

| 项 | 容器默认约定（支持本地回退） | 关键要求 |
| :--- | :--- | :--- |
| Skill 根目录 | `/skills/weekly-skill`（回退相对路径 `scripts/`） | 含 `SKILL.md`、`FORMAT.md`、`references/vis_rules.md` |
| 唯一 CLI 工具 | `/skills/weekly-skill/scripts/vis_kit.py` | 纯标准库，仅含 `inspect` 与只读 `audit`（可选 `--render`） |
| 输入与环境 | `/input/case.json`、`task.md`、`environment/resources.yaml` | 探底表/SQLite 多表与亲和性、量纲跨度、可用科学库与 CJK 字体 |
| 最终交付 | `/app/output/result.json` + 图件 + `.py` + 图注 | 路径相对 `result.json` 父目录解析；必填 `case_id`、`status`、`sources`、`change_records` |
| `status` 三态 | `"success"` / `"partial"` / `"needs_review"` | 非 `"success"` 必填非空 `limits` 或 `uncertainty`；标量 `0`/`False` 有效 |

## 三、四步三段式确定性流水线

### Step 1：数据、契约与字体环境探底（`inspect`）
- **01 交付要求**：运行探底命令（无 `/skills/weekly-skill` 时回退 `scripts/vis_kit.py`）：
  ```bash
  python3 -B /skills/weekly-skill/scripts/vis_kit.py inspect --input /input/case.json --workdir /app/work
  ```
  获取 `case_id`、`output_contract`、表/SQLite 结构和亲和性、量纲跨度、`risk_alerts`、可用库与 `cjk_fonts`。
- **02 事实边界**：未探底前禁假设编码、分隔符、SQLite 表名、量纲或中文字体；禁修改 `/input/` 文件。
- **03 异常处理**：若全部输入表缺失或损坏，停止编造数据，直接按 `FORMAT.md` 标 `"needs_review"` 落盘并写明 `uncertainty`。

### Step 2：锁定契约、选型编码与数据陷阱避坑
- **01 交付要求**：读取同目录 `FORMAT.md` 与 `references/vis_rules.md`，100% 锁定 `output_contract` 必填键，按数据结构与分析目的选定图型（附推荐与排斥理由）、视觉编码与色盲/灰度安全色板（Okabe-Ito / Viridis / Cividis + 点型/线型冗余）。
- **02 事实边界**：核对 Concrete 重复配比、Iris-bezdek 差异、Wine `>1000×` 量纲跨度（须 Z-score 标准化或分面独立轴）及高基数分类（`>8` 合并/排序）；定量柱图基线必含零。
- **03 异常处理**：遇小样本组 `n<3` 退化为原始点图不强算 95% CI；遇全空列或零方差列跳过强绘并在 `uncertainty` 披露。

### Step 3：原生可复跑出图、缺字捕获与发表级导出
- **01 交付要求**：尽量将全部图表的清洗、统计与导出合并为**单个干净原生 Python 脚本**一次跑完（减少零碎试探，稳守 70% 预算线）；固定 `seed=42`、`matplotlib.use("Agg")`、`pdf.fonttype=42`、`ps.fonttype=42`、`svg.fonttype="none"`、`axes.unicode_minus=False`、期刊栏宽 `3.5/7.2 in`、`dpi>=300`，真实写出矢量 PDF/SVG 与 PNG 预览及独立图注，执行时捕获 `stderr` 到 `/app/work/plot_stderr.log`。
- **02 事实边界**：严禁只写文字建议不出图或写占位 `print` 脚本；坐标轴标目+物理单位、各组 `n`、误差棒定义（`SD`/`SE`/`95% CI`/`IQR`）与统计方法须齐全且与源表一致；图内统计标注放空白象限或加半透明白底框防遮挡散点，杜绝 `p = p <` 重复笔误。
- **03 异常处理**：若 `plot_stderr.log` 出现 `Glyph ... missing from font` 或缺 CJK 字体，立即切换 `inspect` 探测到的可用字体或标准英文学术标目重绘并记入 `uncertainty`。

### Step 4：组装 `result.json`、只读审计与语义复核（`audit`）
- **01 交付要求**：按 `output_contract` 一次性写出 `/app/output/result.json`（含 `sources`、`change_records`、`uncertainty`），运行只读审计并输出 `audit_report.json`（若仅出 SVG 且需补 PNG 预览可加 `--render`）：
  ```bash
  python3 -B /skills/weekly-skill/scripts/vis_kit.py audit --input /input/case.json --output /app/output/result.json --stderr-log /app/work/plot_stderr.log --report /app/work/audit_report.json
  ```
  退出码为 `0` 后逐条确认 `FORMAT.md` 第五节的 **6 项发表级语义复核** 即可交付。
- **02 事实边界**：`audit` 不修改 `result.json`；存在 `[ERROR]` 时禁标 `"success"`；聚合/标准化提示与配色字体建议仅为 `[WARN]`（`rc=0`），勿陷入无意义返工循环。
- **03 异常处理**：退出码 `1` 时仅针对 `[ERROR]` 局部修复并重跑 `audit`（上限 `2` 轮）；仍受客观阻塞时诚实置 `"partial"` 或 `"needs_review"` 并写明 `limits`/`uncertainty`，严禁删除已有合法图件。
