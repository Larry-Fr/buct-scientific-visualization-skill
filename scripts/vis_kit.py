#!/usr/bin/env python3
"""Pure-stdlib single CLI (inspect + read-only audit) for scientific data visualization."""
from __future__ import annotations

import argparse, json, re, sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from data_probe import (  # noqa: E402
    URL_RE, classify_role, collect_case_files, detect_scientific_env, find_schema_pollution,
    is_finite_number, load_json_sig, parse_output_contract, probe_any_table, probe_encoding,
)
from media_probe import (  # noqa: E402
    probe_fonts_and_renderers, probe_pdf, probe_png, probe_py_script, probe_stderr_log,
    probe_svg, render_svg_to_png,
)

EXCLUDED_KEYS = {
    "case_id", "status", "limits", "uncertainty", "warnings", "errors", "notes", "logs",
    "sources", "change_records", "change_log", "palette", "x_unit", "y_unit", "unit",
    "error_bar_definition", "selection_rationale", "rejected_alternatives", "reproducible_command",
    "sql_queries", "chart_type", "title", "caption",
}
EXCLUDED_PREFIXES = ("missing", "source", "input", "reference")
AUX_TABLE_HINTS = ("dict", "dictionary", "metadata", "glossary", "lookup", "codebook")
ARTIFACT_EXTS = {".png", ".pdf", ".svg", ".py", ".md", ".txt", ".json", ".csv", ".tsv"}
VISUAL_EXTS = {".png", ".pdf", ".svg"}
VALID_STATUSES = {"success", "partial", "needs_review"}
SECRET_RES = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"), re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b"), re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)
YAML_SECRET_RE = re.compile(
    r"(?im)^([ \t]*[A-Za-z0-9_.-]*?(?:api[_-]?key|secret[_-]?key|access[_-]?key|private[_-]?key|secret|token|password|passwd)\s*[:=]\s*)(?!(?:true|false|null|none|\d+)\s*$)(['\"]?)[^'\"\r\n#{}[\]]{6,}\2"
)

def _non_empty(v: Any) -> bool:
    return v is not None and (True if isinstance(v, (bool, int, float)) else (bool(v.strip()) if isinstance(v, str) else bool(v)))

def _resolve_out(raw: str, result_dir: Path, cwd: Path) -> Path:
    p = Path(raw)
    if p.is_absolute():
        return p
    c1, c2 = (result_dir / p).resolve(), (cwd / p).resolve()
    return c1 if (c1.exists() or not c2.exists()) else c2

def _type_matches(val: Any, expected: str) -> bool:
    if not expected:
        return True
    tmap = {"string": str, "str": str, "boolean": bool, "bool": bool, "array": list, "list": list, "object": dict, "dict": dict}
    for t in (p.strip().lower() for p in expected.split("|") if p.strip()):
        if (t in ("integer", "int") and isinstance(val, int) and not isinstance(val, bool)) or (t in ("number", "float") and is_finite_number(val)) or (t in tmap and isinstance(val, tmap[t]) and not (t in ("string", "str") and isinstance(val, bool))):
            return True
    return False

def _redact_secrets(text: str) -> str:
    for pat in SECRET_RES:
        text = pat.sub("[REDACTED]", text)
    return YAML_SECRET_RE.sub(r"\1[REDACTED]", text)

def _collect_risks(tables: list[dict[str, Any]]) -> list[str]:
    alerts: list[str] = []
    for t in tables:
        name = t.get("id") or Path(t.get("path", "")).name
        if not t.get("exists", True) or t.get("corrupted"):
            alerts.append(f"{'MISSING_INPUT' if not t.get('exists', True) else 'CORRUPTED_SQLITE'}:{name}")
            continue
        low_n = str(name).lower()
        if "iris" in low_n:
            alerts.append(f"KNOWN_DATASET_HINT:{name}:bezdekIris differs from sklearn load_iris (rows 35,38); read /input/ file only")
        elif "concrete" in low_n:
            alerts.append(f"KNOWN_DATASET_HINT:{name}:UCI Concrete may contain natural replicate mix rows (see NON_ID_DUPLICATES); do not deduplicate blindly without task instruction")
        elif "wine" in low_n:
            alerts.append(f"KNOWN_DATASET_HINT:{name}:Wine spans >1000x across features; standardize or facet before multi-feature comparison")
        for st in (t.get("tables") if t.get("kind") == "sqlite" else [t]):
            tname_only = str(st.get("table_name") or "")
            tl = f"{name}.{tname_only}" if tname_only else str(name)
            is_aux_tbl = bool(tname_only) and any(h in tname_only.lower() for h in AUX_TABLE_HINTS)
            for key, tag in (("exact_duplicate_rows", "DUPLICATE_ROWS"), ("non_id_duplicate_rows", "NON_ID_DUPLICATES"), ("ragged_row_count", "RAGGED_ROWS")):
                if (val := st.get(key)) is not None and val > 0:
                    alerts.append(f"{tag}:{tl}:{val}")
            if st.get("duplicate_column_names"):
                alerts.append(f"DUPLICATE_COLUMNS:{tl}:{','.join(st['duplicate_column_names'])}")
            if is_aux_tbl:
                continue
            if (span := st.get("numeric_scale_span_ratio")) is not None and span >= 100.0:
                alerts.append(f"EXTREME_SCALE_SPAN>100x:{tl}:ratio={span}")
            for hc in st.get("high_cardinality_categoricals", []):
                alerts.append(f"HIGH_CARDINALITY_CAT>8:{tl}.{hc['column']}:unique={hc['unique_count']}")
            for mm in st.get("type_affinity_mismatches", []):
                alerts.append(f"TYPE_AFFINITY_MISMATCH:{tl}.{mm['column']}:{mm['issue']}")
            for col in st.get("columns", []):
                if col.get("missing_rate", 0.0) >= 0.3:
                    alerts.append(f"HIGH_MISSING:{tl}.{col['name']}:{col['missing_rate']}")
                if col.get("is_zero_variance"):
                    alerts.append(f"ZERO_VARIANCE:{tl}.{col['name']}")
                if col.get("unit_mixed_count", 0) > 0:
                    alerts.append(f"UNIT_MIXED_STR:{tl}.{col['name']}:{col['unit_mixed_count']}")
            for grp in st.get("candidate_grouping_columns", []):
                if grp.get("min_group_n", 999) < 3:
                    alerts.append(f"SMALL_GROUP_N<3:{tl}.{grp['column']}:min={grp['min_group_n']}")
    return alerts

def _fail_msg(msg: str, is_audit: bool = False, report_path: str = "") -> int:
    obj = {"exit_code": 1, "errors": [msg], "warnings": [], "passes": [], "media_checks": {}} if is_audit else {"error": msg}
    if is_audit and report_path:
        rp = Path(report_path)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False))
    return 1

def cmd_inspect(args: argparse.Namespace) -> int:
    case_path = Path(args.input).resolve()
    try:
        case_data = load_json_sig(case_path) if case_path.is_file() else None
    except Exception as exc:
        return _fail_msg(f"invalid case.json: {exc}")
    if not isinstance(case_data, dict):
        return _fail_msg(f"missing or non-object case.json: {case_path}")
    case_dir, workdir, warnings = case_path.parent, (Path(args.workdir).resolve() if args.workdir else case_path.parent), []
    task_cands = ([Path(args.task).resolve()] if args.task else []) + [case_dir / "task.md", case_dir.parent / "task.md", workdir / "task.md"]
    task_file = next((p for p in task_cands if p.is_file()), None)
    task_excerpt = probe_encoding(task_file.read_bytes())[0][:800].strip() if task_file else ""
    res_cands = (case_dir / "environment" / "resources.yaml", case_dir.parent / "environment" / "resources.yaml", workdir / "environment" / "resources.yaml", workdir.parent / "environment" / "resources.yaml", Path("/app/environment/resources.yaml"), Path("/environment/resources.yaml"))
    res_file = next((p for p in res_cands if p.is_file()), None)
    res_excerpt = _redact_secrets(probe_encoding(res_file.read_bytes())[0][:1000].strip()) if res_file else ""
    tables, dictionaries, constraints, docs = [], [], [], []
    for hint, fpath in collect_case_files(case_data, case_dir, workdir, case_path=case_path):
        role = classify_role(hint, fpath)
        if role == "tables":
            entry: dict[str, Any] = {"id": fpath.stem, "path": str(fpath), "exists": fpath.exists()}
            if fpath.is_file():
                try:
                    entry.update(probe_any_table(fpath))
                except Exception as exc:
                    warnings.append(f"Failed probing {fpath.name}: {exc}")
                    entry["corrupted"] = True
            else:
                warnings.append(f"Declared input table missing: {fpath}")
            tables.append(entry)
        else:
            snippet = probe_encoding(fpath.read_bytes())[0][:400].strip() if fpath.is_file() else ""
            {"dictionaries": dictionaries, "constraints": constraints, "docs": docs}[role].append({"path": str(fpath), "exists": fpath.exists(), "excerpt": snippet})
    payload = {
        "case_id": str(case_data.get("case_id") or ""), "output_contract": parse_output_contract(case_data.get("output_contract")),
        "tables": tables, "dictionaries": dictionaries, "constraints_files": constraints, "docs": docs,
        "risk_alerts": _collect_risks(tables), "task_md_excerpt": task_excerpt,
        "env": {"python_version": sys.version.split()[0], "resources_yaml_found": res_file is not None, "resources_yaml_path": str(res_file) if res_file else None, "resources_yaml_excerpt": res_excerpt, "packages": detect_scientific_env(), **probe_fonts_and_renderers()},
        "warnings": warnings,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0

def _collect_declared_artifacts(result_data: dict[str, Any], explicit_keys: list[str], result_dir: Path, cwd: Path) -> list[tuple[str, Path]]:
    items, seen = [], set()
    def _walk(node: Any, key_name: str) -> None:
        low = key_name.lower()
        if low in EXCLUDED_KEYS or any(low.startswith(p) for p in EXCLUDED_PREFIXES):
            return
        if isinstance(node, dict):
            for k, v in node.items():
                _walk(v, str(k))
        elif isinstance(node, list):
            for x in node:
                _walk(x, key_name)
        elif isinstance(node, str) and node.strip():
            s = node.strip()
            if len(s) >= 260 or URL_RE.match(s) or (" " in s and ("--" in s or s.lower().startswith(("python ", "python3 ", "bash ", "sh ", "rscript ")))):
                return
            suf = Path(s).suffix.lower()
            is_path = suf in ARTIFACT_EXTS or (key_name in explicit_keys and ("/" in s or "\\" in s or " " not in s))
            if is_path:
                ap = _resolve_out(s, result_dir, cwd)
                if (key_name, ap) not in seen:
                    seen.add((key_name, ap))
                    items.append((key_name, ap))
    _walk(result_data, "")
    return items

def _check_advisory_annotations(res_data: dict[str, Any], warnings: list[str]) -> None:
    blob = json.dumps(res_data, ensure_ascii=False).lower()
    if not any(tok in blob for tok in ("unit", "mpa", "kpa", "mg/", "ug/", "μg/", "cm", "mm", "ratio", "score", "%", "°c", "℃")):
        warnings.append("[Check 4] No explicit physical unit tokens detected in result.json/captions; verify axis units.")
    if not re.search(r"(?:\bn\s*=|\bsample_size|\bsample_sizes|\btotal_valid)", blob):
        warnings.append("[Check 4] No explicit sample size (n=...) markers detected in result.json/captions.")
    if not any(tok in blob for tok in ("sd", "se", "95% ci", "ci", "iqr", "median", "error_bar", "no error bar", "raw points")):
        warnings.append("[Check 4] No explicit error-bar/dispersion definition (SD/SE/95% CI/IQR) detected in result.json/captions.")

def cmd_audit(args: argparse.Namespace) -> int:
    errors, warnings, passes, media_checks = [], [], [], {}
    case_path, res_path, cwd = Path(args.input).resolve(), Path(args.output).resolve(), Path.cwd().resolve()
    try:
        case_data = load_json_sig(case_path)
    except Exception as exc:
        return _fail_msg(f"[Check 1] Invalid case.json: {exc}", True, args.report)
    try:
        res_data = load_json_sig(res_path)
    except Exception as exc:
        return _fail_msg(f"[Check 1] Invalid result.json: {exc}", True, args.report)
    if not isinstance(res_data, dict):
        return _fail_msg("[Check 1] result.json must be a JSON object.", True, args.report)

    contract = parse_output_contract(case_data.get("output_contract"))
    exp_cid, got_cid = str(case_data.get("case_id") or ""), str(res_data.get("case_id") or "")
    if exp_cid and got_cid != exp_cid:
        errors.append(f"[Check 1] case_id mismatch: expected '{exp_cid}', got '{got_cid}'")
    status = str(res_data.get("status") or "").strip()
    if status not in VALID_STATUSES:
        errors.append(f"[Check 1] Invalid status '{status}', must be one of {sorted(VALID_STATUSES)}")
    if pollution := find_schema_pollution(res_data):
        errors.append(f"[Check 1] JSON Schema meta-keywords leaked: {pollution}")
    for rk in contract["required_keys"]:
        val = res_data.get(rk)
        ok_chg = rk.lower() in ("change_records", "change_log") and isinstance(val, list)
        if rk not in res_data or (not ok_chg and not _non_empty(val)):
            errors.append(f"[Check 1] Missing/empty required key '{rk}'")
        elif rk in contract["field_types"] and not _type_matches(val, contract["field_types"][rk]):
            errors.append(f"[Check 1] Type mismatch for '{rk}': expected {contract['field_types'][rk]}")
    if "change_records" not in res_data and "change_log" not in res_data:
        warnings.append("[Check 1] Missing 'change_records' audit trail.")
    passes.append("[Check 1] Contract & schema zero-pollution check completed.")

    total_tables, bad_tables = 0, 0
    for hint, fp in collect_case_files(case_data, case_path.parent, case_path.parent, case_path=case_path):
        if classify_role(hint, fp) == "tables":
            total_tables += 1
            if not fp.is_file():
                bad_tables += 1
            else:
                try:
                    if probe_any_table(fp).get("corrupted"):
                        bad_tables += 1
                except Exception:
                    bad_tables += 1
    if status in ("partial", "needs_review") and not (_non_empty(res_data.get("limits")) or _non_empty(res_data.get("uncertainty"))):
        errors.append(f"[Check 6] Status '{status}' requires non-empty 'limits' or 'uncertainty'")
    if total_tables > 0 and bad_tables == total_tables and status == "success":
        errors.append("[Check 6] All input tables are missing or corrupted; cannot report status='success'")

    artifacts = _collect_declared_artifacts(res_data, contract["explicit_artifact_keys"], res_path.parent, cwd)
    best_renderer = probe_fonts_and_renderers()["best_renderer"] if args.render else None
    visual_found = 0
    for key, ap in artifacts:
        if args.render and ap.suffix.lower() == ".svg" and ap.is_file():
            png_sib = ap.with_suffix(".png")
            if not png_sib.is_file() or png_sib.stat().st_mtime < ap.stat().st_mtime:
                ok_r, msg_r = render_svg_to_png(ap, png_sib, best_renderer)
                (passes if ok_r else warnings).append(f"[Render] {ap.name} -> {png_sib.name}: {msg_r}")
        if not ap.is_file() or ap.stat().st_size == 0:
            errors.append(f"[Check 2] Declared artifact missing or empty ({key}): {ap}")
            continue
        suf = ap.suffix.lower()
        if suf in VISUAL_EXTS:
            visual_found += 1
        if suf == ".png":
            pinfo = probe_png(ap)
            media_checks[ap.name] = pinfo
            if pinfo.get("probe_status") == "invalid" or pinfo.get("blank_or_corrupt"):
                errors.append(f"[Check 3] Invalid or blank PNG ({key}): {ap.name} ({pinfo.get('reason') or 'non_bg_ratio=' + str(pinfo.get('non_bg_ratio'))})")
            else:
                if pinfo.get("dpi_x") and pinfo["dpi_x"] < 300:
                    warnings.append(f"[Check 5] PNG {ap.name} embedded DPI={pinfo['dpi_x']} < 300.")
                for adv in pinfo.get("palette_advisories", []):
                    warnings.append(f"[Check 5] PNG {ap.name}: {adv}")
        elif suf == ".pdf":
            pdf_info = probe_pdf(ap)
            media_checks[ap.name] = pdf_info
            if not pdf_info["valid"]:
                errors.append(f"[Check 3] Invalid PDF ({key}): {ap.name} ({pdf_info['reason']})")
            elif pdf_info.get("has_type3_fonts"):
                warnings.append(f"[Check 5] PDF {ap.name} contains Type3 bitmap fonts; set pdf.fonttype=42.")
        elif suf == ".svg":
            svg_info = probe_svg(ap)
            media_checks[ap.name] = svg_info
            if not svg_info["valid"]:
                errors.append(f"[Check 3] Invalid SVG ({key}): {ap.name} ({svg_info.get('error') or 'missing svg/canvas'})")
            else:
                if svg_info["dangling_refs"]:
                    warnings.append(f"[Check 5] SVG {ap.name} dangling refs: {svg_info['dangling_refs'][:5]}")
                if svg_info["has_cjk_text"] and not svg_info["has_safe_cjk_font"]:
                    warnings.append(f"[Check 5] SVG {ap.name} has CJK text without declared safe CJK font.")
                for gi in svg_info["geometry_issues"]:
                    warnings.append(f"[Check 5] SVG {ap.name}: {gi}")
                for adv in svg_info["palette_advisories"]:
                    warnings.append(f"[Check 5] SVG {ap.name}: {adv}")
        else:
            txt, _, _, rep = probe_encoding(ap.read_bytes())
            if rep:
                errors.append(f"[Check 3] Replacement char U+FFFD in {ap.name}")
            if any(pat.search(txt) for pat in SECRET_RES):
                errors.append(f"[Check 3] Potential secret leaked in {ap.name}")
            if suf == ".py":
                py_info = probe_py_script(ap, txt)
                media_checks[ap.name] = py_info
                if not py_info["syntax_ok"]:
                    errors.append(f"[Check 2] Python syntax error in {ap.name}: {py_info['error']}")
                elif status == "success" and not py_info["has_plot_or_write"]:
                    errors.append(f"[Check 2] Script {ap.name} has no plotting or file-output calls (stub detected).")
                for adv in py_info["advisories"]:
                    warnings.append(f"[Check 5] {adv}")

    disk_visuals = [p for p in res_path.parent.iterdir() if p.is_file() and p.suffix.lower() in VISUAL_EXTS and p.stat().st_size > 0] if res_path.parent.is_dir() else []
    if status == "success" and visual_found == 0 and not disk_visuals:
        errors.append("[Check 6] status='success' but no visual artifacts (.png/.pdf/.svg) declared or found in output directory.")
    if status == "success" and not _non_empty(res_data.get("sources")):
        warnings.append("[Check 4] Missing 'sources' provenance list.")
    _check_advisory_annotations(res_data, warnings)
    passes.append(f"[Check 2/3] Audited {len(artifacts)} declared artifact(s); visuals_declared={visual_found}, disk_visuals={len(disk_visuals)}.")

    if args.stderr_log:
        slog = Path(args.stderr_log)
        if slog.is_file():
            glyph_warns = probe_stderr_log(probe_encoding(slog.read_bytes())[0])
            for gw in glyph_warns:
                warnings.append(f"[Check 5] stderr font/glyph warning: {gw}")
            media_checks["stderr_log_warnings"] = glyph_warns
        else:
            warnings.append(f"[Check 5] Specified stderr log not found: {slog}")

    code = 1 if errors else 0
    out_obj = {"exit_code": code, "errors": errors, "warnings": warnings, "passes": passes, "media_checks": media_checks}
    if args.report:
        rp = Path(args.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(out_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out_obj, ensure_ascii=False, indent=2))
    return code

def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Scientific data visualization inspect & read-only audit CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_ins = sub.add_parser("inspect")
    for a, kw in (("--input", {"required": True}), ("--workdir", {"default": ""}), ("--task", {"default": ""})):
        p_ins.add_argument(a, **kw)
    p_aud = sub.add_parser("audit")
    for a, kw in (("--input", {"required": True}), ("--output", {"required": True}), ("--stderr-log", {"default": ""}), ("--report", {"default": ""}), ("--render", {"action": "store_true"})):
        p_aud.add_argument(a, **kw)
    ns = parser.parse_args()
    return cmd_inspect(ns) if ns.cmd == "inspect" else cmd_audit(ns)

if __name__ == "__main__":
    sys.exit(main())
