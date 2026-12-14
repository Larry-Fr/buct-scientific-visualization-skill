# FORMAT.md — 科研数据可视化输出契约、交付规范与语义复核清单

本文档定义「科研数据可视化」Skill 的异构 `output_contract` 适配规则、默认回退交付结构、发表级图件与只读审计流程、最小调用示例、适用边界、`status` 判定表及第五节发表级复核清单。

---

## 一、异构 `output_contract` 适配与命名优先原则

构建 `/app/output/result.json` 前，必须以 `vis_kit.py inspect` 解析出的 `output_contract` 为唯一结构基准：

1. **四态契约解析规则**：
   - `json_schema`：展开业务必填键（支持 `required`、`properties`、`allOf` 浅层合并及 `$defs`）；若无 `required` 则提取非元关键字属性名。
   - `list`：直接将字符串列表视为 `result.json` 必填字段名。
   - `dict`：提取非元关键字的业务键名及其期望类型/路径。
   - `none`：未显式声明契约时，默认要求 `case_id`、`status`、`figures`、`reproducible_script`、`captions`、`sources`、`change_records`。
2. **零 Schema 污染禁令**：严禁将 `$schema`、`$id`、`$defs`、`properties`、`required`、`allOf`、`anyOf`、`oneOf`、`items`、`additionalProperties` 等 JSON Schema 元关键字写入 `result.json`。
3. **命名与结构 100% 优先原则**：`output_contract`（及 `task.md`）指定的键名、路径或内嵌结构（如 `plots`、`charts`、`figure_files`、`figure_captions`、`script_path`、`report_md`）拥有 **100% 优先级**；**仅当未指定自定义结构时，才回退使用第二节默认结构**。
4. **只读审计与零清空铁律**：
   - `vis_kit.py audit` 为**只读校验**，仅在指定路径输出 `audit_report.json`（可选 `--render` 按 `mtime` 将缺失或过期的 SVG 渲染为 PNG 预览），**严禁自动改写 `result.json` 键名**，避免破坏未知 Schema（`additionalProperties: false`）或诱发两遍重写死锁。
   - 相对路径优先相对 `result.json` 父目录解析，回退 `cwd`；标量 `0` 与 `False` 均属有效非空值；磁盘已真实生成的合法图件/脚本严禁清空为 `null` 或 `[]`。

---

## 二、默认回退交付结构与发表级规范（无定制契约时适用）

### 1. 入口清单：`result.json`
- `case_id`：与 `/input/case.json` 一致；
- `status`：`"success" | "partial" | "needs_review"`；
- `sources`：全部原始输入文件与 SHA-256 摘要列表；
- `change_records`：**数据处理与可视化口径修改记录列表**（每条建议含 `step`、`action`、`target`、`rule`、`affected_rows`、`reason`；若原表未作修改可记 `[{"action": "no_modification", "reason": "input_clean"}]` 或 `[]`）；
- `figures`（或契约指定键）：每张已生成图表的结构化清单（含 `id`、`title`、`chart_type`、`selection_rationale`、`rejected_alternatives`、`vector_path`（`.pdf`/`.svg`）、`preview_png`（`≥ 300 dpi` `.png`）、`source_tables`、`x_unit`/`y_unit`、`error_bar_definition`、`sample_sizes`、`palette`、`caption`）；
- `reproducible_script`：独立可复跑原生 Python 绘图脚本路径（如 `generate_figures.py`，固定随机种子 `seed=42`，零私有绘图 DSL）；
- `captions`：独立于正文可读懂的完整图注集合（或 `figure_captions.md` 路径）；
- `limits` 与 `uncertainty`：如实披露数据缺项、字体回退、未去重重复观测或环境受限项。

### 2. 原生可复跑脚本与发表级图件规范
1. **零私有绘图 DSL**：直接在 `/app/work` 或 `/app/output` 编写干净的原生 `matplotlib` / `seaborn` / `scipy` / `sqlite3` 绘图脚本，不引入 `plot_spec.json` 或强制 `plot_manifest.json`；脚本开头设置 `matplotlib.use("Agg")` 并固定种子 `seed=42`。
2. **发表级导出参数**：矢量 PDF/SVG 须嵌入可用字体（`pdf.fonttype = 42`、`ps.fonttype = 42`、`svg.fonttype = "none"`、`axes.unicode_minus = False`）；位图预览 `dpi >= 300`；尺寸匹配期刊单栏（`3.5 in`）或双栏（`7.2 in`）；最小字号 `≥ 7 pt`，线宽 `≥ 0.75 pt`。
3. **缺字日志捕获与无视觉确定性校验**：运行绘图脚本时须捕获 `stderr`（可保存至 `/app/work/plot_stderr.log` 并传给 `audit --stderr-log`），拦截 `Glyph ... missing from font` 告警并立即回退至 `inspect` 探测到的可用 CJK 字体或标准英文学术标目重绘；纯文本容器中**严禁声称“肉眼检查了图片”**，统一以 `vis_kit.py audit` 的 PNG 逆滤波像素扫描、PDF `%%EOF` 尾标、SVG XML/字体/色板探针和 `ast.parse` 语法校验为依据。

---

## 三、最小合法样例与端到端调用流程

> **【示意输出，非正式案例结果】**：以下脱敏样例仅用于说明默认回退接口与流程，不冒充任何官方真实案例或评测输出；若赛题 `output_contract` 指定了其他键名，须 100% 以 `output_contract` 为准。

### 最小合法 `result.json` 示意样例
```json
{
  "case_id": "demo-vis-01",
  "status": "success",
  "sources": ["concrete.sqlite (sha256: ab12cd34...)"],
  "change_records": [
    {
      "step": "missing_normalization",
      "action": "parse_sentinel_to_null",
      "target": "concrete_samples.compressive_strength_mpa",
      "rule": "sentinel_tokens_to_NA_not_zero",
      "affected_rows": 2,
      "reason": "converted '-999' and 'ND' to NaN; kept 25 natural duplicate mix rows per task policy"
    }
  ],
  "figures": [
    {
      "id": "Fig1",
      "title": "Compressive Strength vs. Water-to-Cement Ratio Across Curing Ages",
      "chart_type": "faceted_scatter_with_trend_and_95ci",
      "selection_rationale": "Continuous bivariate trend across age strata; facets prevent overplotting.",
      "rejected_alternatives": "Bar chart rejected because it hides continuous distribution and variance.",
      "vector_path": "fig1_strength_trend.pdf",
      "preview_png": "fig1_strength_trend.png",
      "x_unit": "ratio (w/c, dimensionless)",
      "y_unit": "MPa",
      "error_bar_definition": "95% CI shaded band around OLS/LOESS fit",
      "sample_sizes": {"total_valid": 1028, "7d": 126, "28d": 425, "90d": 154},
      "palette": "Okabe-Ito (#0072B2, #D55E00, #009E73)",
      "caption": "Figure 1. Concrete compressive strength (MPa) vs. water-to-cement ratio across curing ages (n=1028 valid observations after removing 2 '-999'/'ND' sentinels; 25 replicate mix records retained). Lines show trend with 95% CI bands; colors follow Okabe-Ito colorblind-safe palette with distinct markers."
    }
  ],
  "reproducible_script": "generate_figures.py",
  "captions": "figure_captions.md",
  "limits": [],
  "uncertainty": ["25 replicate mix ratio records retained without deduplication per input specification."]
}
```

### 最小端到端调用流程
```bash
# Step 1: 探底输入数据、SQLite 多表/亲和性、output_contract、科学库与系统可用字体
python3 -B /skills/weekly-skill/scripts/vis_kit.py inspect --input /input/case.json --workdir /app/work

# Step 2-4: 编写并运行原生可复跑绘图脚本（捕获 stderr 缺字告警），同步写出 PDF/SVG + 300dpi PNG 预览
python3 -B /app/output/generate_figures.py --input /input/case.json --output /app/output 2> /app/work/plot_stderr.log

# Step 5: 写入 /app/output/result.json 后执行只读确定性审计（仅写 audit_report.json，不改 result.json）
python3 -B /skills/weekly-skill/scripts/vis_kit.py audit --input /input/case.json --output /app/output/result.json --stderr-log /app/work/plot_stderr.log --report /app/work/audit_report.json
```

---

## 四、适用边界与 `status` 三态判定

- **适用范围**：科研表格（CSV/TSV/JSON/JSONL）与多表 SQLite 数据库的口径确认、图表选型与反例解释、视觉编码映射、统计标注与独立图注生成、色盲/灰度安全配色、期刊栏宽与发表级矢量/高分辨率位图导出及可复跑代码交付。
- **明确不适用**：实验方案设计、新统计方法理论创新、整篇论文正文撰写与商业/艺术向图像后期修图；禁止提交预制答案或自带正式测试集。

| `status` | 触发条件 | 必填附加字段 |
| :--- | :--- | :--- |
| `"success"` | `audit` 退出码 `0`、全部必需图件/预览/可复跑代码/图注均真实落盘且无阻塞性输入缺陷；**源数据存在客观缺项（如某列缺失或小样本组）但已如实披露且图件完整交付时，仍应标 `"success"`** | `sources` 非空 |
| `"partial"` | 存在局部环境或输入阻塞（如缺某渲染器仅交付 SVG/代码、部分辅表损坏或 `audit` 修复达 2 轮仍有局部缺项），但主体图件或可复跑脚本已真实落盘 | 非空 `limits` 或 `uncertainty` |
| `"needs_review"` | 致命阻塞（`case.json` 缺失、全部输入数据/SQLite 损坏或无任何可绘有效数据） | 非空 `limits` 或 `uncertainty` |

---

## 五、发表级可视化语义复核清单（`audit` 通过后逐项确认）

1. **源数据一一对应**：图中所有数值、分组样本量 `n`、单位、过滤/去重口径与 `change_records` 及原始表 100% 自洽，未用 `sklearn`/`seaborn` 内置数据冒充输入，未把 `-999`/`ND` 当 `0`。
2. **图型与编码合理**：图表类型匹配数据结构与分析目的并给出选型理由与排斥理由；柱状图基线含零（或改用点图/折线并显式声明截断）；高维跨量纲已标准化或分面。
3. **标注与独立图注完整**：坐标轴标目+物理单位、图例、误差线定义（`SD`/`SE`/`95% CI`/`IQR`）、显著性标记与统计方法、面板编号（`A/B/C`）齐备，图注不依赖正文即可独立读懂。
4. **色盲与灰度可读性**：使用 Okabe-Ito 或 Viridis/Cividis 等色盲与灰度单调安全色板，辅以点型/线型冗余编码，无红绿高危撞色，缩放至单栏宽度文字仍清晰无遮挡。
5. **发表级导出与零缺字**：矢量 PDF/SVG 字体嵌入合规、PNG 预览 `≥ 300 dpi` 且非空白/损坏、`stderr` 无 `Glyph missing` 缺字告警。
6. **可复跑与诚实契约**：`.py` 脚本通过 `ast.parse` 且已实跑复现磁盘图件；`result.json` 零 Schema 元关键字污染，`uncertainty` 诚实披露所有边界与限制。
