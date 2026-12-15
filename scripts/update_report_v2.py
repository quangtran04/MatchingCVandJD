"""Update Chapter 5 tables in the DOCX report from validated v2 results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]


def _fmt(value, digits=4):
    if value is None:
        return "N/A"
    return f"{value:.{digits}f}".replace(".", ",")


def _set_cell(cell, text):
    if cell.paragraphs and cell.paragraphs[0].runs:
        cell.paragraphs[0].runs[0].text = text
        for run in cell.paragraphs[0].runs[1:]:
            run.text = ""
        for extra in cell.paragraphs[1:]:
            extra.text = ""
    else:
        cell.text = text


def _build_markdown_summary(dev, ablation, holdout):
    lines = ["# Bảng tổng hợp kết quả thực nghiệm v2 (từ nhãn người xác minh)", ""]
    if dev.get("agreement"):
        ag = dev["agreement"]
        lines.extend([
            "## 1. Đồng thuận liên người chấm (Development — 80 CV)",
            f"- Cohen's Kappa: {_fmt(ag.get('cohen_kappa'))}",
            f"- Quadratic Weighted Kappa: {_fmt(ag.get('weighted_kappa'))}",
            f"- Spearman rho: {_fmt(ag.get('spearman'))}",
            f"- Exact agreement: {_fmt(ag.get('exact_agreement'))}",
            f"- Cặp chênh >= 2 điểm: {len(ag.get('needs_adjudication', []))}",
            "",
        ])
    if dev.get("extraction"):
        ex = dev["extraction"]
        lines.extend([
            f"## 2. Trích xuất độc lập ({ex['n_cvs']} CV)",
            (
                f"- Skill Precision / Recall / F1: {_fmt(ex.get('skill_precision'))} / "
                f"{_fmt(ex.get('skill_recall'))} / {_fmt(ex.get('skill_f1'))}"
            ),
            (
                f"- Taxonomy coverage: {_fmt(ex.get('taxonomy_gold_skill_mention_coverage'))} "
                f"({ex.get('taxonomy_covered_total')})"
            ),
            "",
        ])
    if dev.get("ranking_macro"):
        lines.append("## 3. Xếp hạng Macro-average (4 JD × 20 CV)")
        lines.append("| Hệ thống | Spearman | Kendall | nDCG@5 | Precision@5 |")
        lines.append("| --- | --- | --- | --- | --- |")
        for sys_name in ("proposed", "keyword", "tfidf", "sbert"):
            m = dev["ranking_macro"].get(sys_name, {})
            lines.append(
                f"| {sys_name} | {_fmt(m.get('spearman'))} | {_fmt(m.get('kendall'))} | "
                f"{_fmt(m.get('ndcg_at_5'))} | {_fmt(m.get('precision_at_5'))} |"
            )
        lines.append("")
    if dev.get("human_evidence"):
        ev = dev["human_evidence"]
        lines.extend([
            f"## 4. Kiểm tra tính giải thích ({ev['n']} bằng chứng)",
            (
                f"- Tỷ lệ đúng (Rater 1 / Rater 2 / Cả hai): "
                f"{_fmt(ev.get('rater_1_correct_rate'))} / {_fmt(ev.get('rater_2_correct_rate'))} / "
                f"{_fmt(ev.get('both_correct_rate'))}"
            ),
            f"- Cohen's Kappa: {_fmt(ev.get('cohen_kappa'))}",
            "",
        ])
    if holdout and holdout.get("ranking_macro"):
        lines.append("## 5. Tập giữ riêng Holdout (4 JD × 5 CV = 20 CV)")
        lines.append("| Hệ thống | Spearman | Kendall | nDCG@5 | Precision@5 |")
        lines.append("| --- | --- | --- | --- | --- |")
        for sys_name in ("proposed", "keyword", "tfidf", "sbert"):
            m = holdout["ranking_macro"].get(sys_name, {})
            lines.append(
                f"| {sys_name} | {_fmt(m.get('spearman'))} | {_fmt(m.get('kendall'))} | "
                f"{_fmt(m.get('ndcg_at_5'))} | {_fmt(m.get('precision_at_5'))} |"
            )
        lines.append("")
    if ablation:
        lines.append("## 6. Tóm tắt Ablation (Development)")
        lines.append("| Cấu hình | Điểm TB | Số CV đổi điểm | Ca thử thách đạt |")
        lines.append("| --- | --- | --- | --- |")
        for key_name in (
            "full_system", "without_semantic", "without_one_to_one",
            "without_job_fit", "without_dynamic_weights", "without_project_bonus",
        ):
            item = ablation.get(key_name, {})
            lines.append(
                f"| {key_name} | {_fmt(item.get('mean_score'), 2)} | "
                f"{item.get('changed_cv_count', 'N/A')} | "
                f"{item.get('development_challenge_passes', 'N/A')}/40 |"
            )
        lines.append("")
    return "\n".join(lines)


def update_docx_tables(docx_path: Path, dev: dict, ablation: dict) -> list[str]:
    doc = Document(docx_path)
    updated = []
    # Table 35: Agreement
    if dev.get("agreement") and len(doc.tables) > 35:
        ag = dev["agreement"]
        tbl = doc.tables[35]
        vals = [
            _fmt(ag.get("cohen_kappa")),
            _fmt(ag.get("weighted_kappa")),
            _fmt(ag.get("spearman")),
            f"{ag.get('exact_agreement', 0) * 100:.1f}%".replace(".", ","),
            str(len(ag.get("needs_adjudication", []))),
        ]
        for row_idx, val in enumerate(vals, start=1):
            if row_idx < len(tbl.rows):
                _set_cell(tbl.rows[row_idx].cells[1], val)
        updated.append("Table 35 (Agreement)")

    # Table 39: Baselines vs Proposed (macro row & per-JD if matching)
    if dev.get("ranking_macro") and len(doc.tables) > 39:
        tbl = doc.tables[39]
        macro = dev["ranking_macro"]
        name_map = {
            "đề xuất": "proposed",
            "từ khóa": "keyword",
            "tf-idf": "tfidf",
            "sbert": "sbert",
        }
        for row in tbl.rows[1:]:
            label = row.cells[0].text.strip().lower()
            if "trung bình" in label or "macro" in label:
                for token, sys_key in name_map.items():
                    if token in label and sys_key in macro:
                        m = macro[sys_key]
                        _set_cell(row.cells[1], _fmt(m.get("spearman")))
                        _set_cell(row.cells[2], _fmt(m.get("kendall")))
                        _set_cell(row.cells[3], _fmt(m.get("ndcg_at_5")))
                        _set_cell(row.cells[4], _fmt(m.get("precision_at_5")))
        updated.append("Table 39 (Baselines macro)")

    # Table 41: Ablation
    if ablation and len(doc.tables) > 41:
        tbl = doc.tables[41]
        ab_order = [
            "full_system",
            "without_semantic",
            "without_one_to_one",
            "without_job_fit",
            "without_dynamic_weights",
            "without_project_bonus",
        ]
        for idx, cfg_name in enumerate(ab_order, start=1):
            if idx >= len(tbl.rows) or cfg_name not in ablation:
                continue
            entry = ablation[cfg_name]
            _set_cell(tbl.rows[idx].cells[4], _fmt(entry.get("mean_score"), 2))
            if "ranking" in entry:
                jds = entry["ranking"].values()
                for col, metric in ((1, "spearman"), (2, "kendall"), (3, "ndcg_at_5")):
                    vals = [g["proposed"][metric] for g in jds if g["proposed"][metric] is not None]
                    avg = sum(vals) / len(vals) if vals else None
                    _set_cell(tbl.rows[idx].cells[col], _fmt(avg))
        updated.append("Table 41 (Ablation)")

    doc.save(docx_path)
    return updated


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v2-dir", type=Path, default=ROOT / "evaluation_results/v2")
    parser.add_argument(
        "--docx", type=Path, default=ROOT / "baocao/baocao_hoan_chinh_da_ra_soat.docx"
    )
    parser.add_argument("--force", action="store_true", help="Write summary even if pending")
    args = parser.parse_args(argv)

    dev_path = args.v2_dir / "development/summary.json"
    ab_path = args.v2_dir / "development/ablation_and_sensitivity.json"
    holdout_path = args.v2_dir / "holdout/summary.json"

    dev = json.loads(dev_path.read_text(encoding="utf-8"))
    ablation = json.loads(ab_path.read_text(encoding="utf-8")) if ab_path.exists() else {}
    holdout = json.loads(holdout_path.read_text(encoding="utf-8")) if holdout_path.exists() else {}

    if dev.get("pending") and not args.force:
        print("Cannot update DOCX yet — development split still has pending items:")
        for k, msg in dev["pending"].items():
            print(f"  - {k}: {msg}")
        print("Complete human annotations and run `python -m scripts.reproduce_all` first.")
        return 2

    md_path = args.v2_dir / "report_tables_v2.md"
    md_path.write_text(_build_markdown_summary(dev, ablation, holdout), encoding="utf-8")
    updated = update_docx_tables(args.docx, dev, ablation)
    print(f"Wrote {md_path} and updated DOCX tables: {', '.join(updated)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
