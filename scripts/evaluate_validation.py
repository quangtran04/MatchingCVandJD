"""Additional automated checks; no result in this script is a human annotation.

Run with: python -m scripts.evaluate_validation
Outputs are separate from the original benchmark and existing human ratings.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from unittest.mock import patch

from app.application import job_alignment, matching, skill_matching
from app.application.job_extraction import extract_job_profile
from app.application.matching import MatchConfig, match_profiles
from app.application.profile_extraction import extract_cv_profile
from app.application.text_extraction import extract_text
from scripts.evaluate_dataset import ndcg_at_k, spearman_rho

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evaluation_results" / "supplementary"
AS_OF = date(2026, 11, 22)
HEADINGS = {
    "SUMMARY": "summary",
    "MỤC TIÊU NGHỀ NGHIỆP": "summary",
    "MỤC TIÊU / SUMMARY": "summary",
    "KINH NGHIỆM LÀM VIỆC": "experience",
    "WORK EXPERIENCE": "experience",
    "EXPERIENCE": "experience",
    "KINH NGHIỆM LÀM VIỆC / WORK EXPERIENCE": "experience",
    "DỰ ÁN": "projects",
    "PROJECTS": "projects",
    "DỰ ÁN / PROJECTS": "projects",
    "HỌC VẤN": "education",
    "EDUCATION": "education",
    "HỌC VẤN / EDUCATION": "education",
    "KỸ NĂNG": "skills",
    "SKILLS": "skills",
    "KỸ NĂNG / SKILLS": "skills",
    "NGOẠI NGỮ": "languages",
    "LANGUAGES": "languages",
    "NGOẠI NGỮ / LANGUAGES": "languages",
    "CHỨNG CHỈ": "certificates",
    "CERTIFICATES": "certificates",
}
FIELDS = ("email", "phone", "experience", "education", "languages", "projects")


def reference_sections(raw: str) -> dict[str, str]:
    """Read literal dataset headings, without calling the production section parser."""
    blocks: dict[str, list[str]] = {"personal": []}
    current = "personal"
    for line in raw.splitlines():
        key = unicodedata.normalize("NFC", line.strip()).upper()
        if key in HEADINGS:
            current = HEADINGS[key]
            blocks.setdefault(current, [])
        else:
            blocks[current].append(line)
    return {key: "\n".join(lines).strip() for key, lines in blocks.items()}


def tokens(value: str) -> Counter:
    """Ignore case, whitespace and punctuation, retaining token multiplicities."""
    value = unicodedata.normalize("NFC", value).casefold()
    return Counter(re.findall(r"[^\W_]+", value, flags=re.UNICODE))


def flatten_field(profile: dict, field: str) -> str:
    values = profile.get(field) or []
    if field == "languages":
        return " ".join(values)
    return " ".join(
        " ".join(str(entry.get(key) or "") for key in ("title", "date", "details"))
        for entry in values
    )


def references(blocks: dict[str, str]) -> dict[str, str]:
    personal = blocks["personal"]
    email = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", personal)
    phone = re.search(r"\b0\d{2,3}[ .-]?\d{3}[ .-]?\d{3,4}\b", personal)
    return {
        "email": email.group(0).casefold() if email else "",
        "phone": re.sub(r"\D", "", phone.group(0)) if phone else "",
        **{key: blocks.get(key, "") for key in FIELDS[2:]},
    }


def predicted(profile: dict, field: str) -> str:
    if field in {"email", "phone"}:
        value = profile["personal_info"].get(field) or ""
        return re.sub(r"\D", "", value) if field == "phone" else value.casefold()
    return flatten_field(profile, field)


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def rank_metrics(records: list[dict], scores: list[float]) -> dict:
    values = []
    for jd_id in sorted({row["jd_id"] for row in records}):
        indices = [i for i, row in enumerate(records) if row["jd_id"] == jd_id]
        preds = [scores[i] for i in indices]
        truth = [records[i]["rating"] for i in indices]
        values.append((spearman_rho(preds, truth), ndcg_at_k(preds, truth)))
    return {
        "spearman_macro": round(sum(v[0] for v in values) / len(values), 4),
        "ndcg5_macro": round(sum(v[1] for v in values) / len(values), 4),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "evaluation_results/human_ratings.csv").open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        ratings = {
            (row["jd_id"], row["cv_file"]): float(row["avg_human_score"])
            for row in csv.DictReader(stream)
        }
    records, field_rows, manifest, negative_rows = [], [], [], []
    for directory in sorted((ROOT / "CV_JD_Dataset").iterdir()):
        jd_file = next(file for file in directory.iterdir() if file.is_file())
        jd_text, _ = extract_text(jd_file.read_bytes(), jd_file.name)
        jd_profile = extract_job_profile(jd_text)
        manifest.append({
            "file": jd_file.relative_to(ROOT).as_posix(),
            "sha256": hashlib.sha256(jd_file.read_bytes()).hexdigest(),
        })
        for file in sorted((directory / "CVs").iterdir()):
            raw, _ = extract_text(file.read_bytes(), file.name)
            raw = raw.replace("\r\n", "\n").replace("\r", "\n")
            profile = extract_cv_profile(raw)
            blocks = reference_sections(raw)
            refs = references(blocks)
            record = {
                "jd_id": directory.name,
                "cv_file": file.name,
                "cv": profile,
                "jd": jd_profile,
                "rating": ratings[(directory.name, file.name)],
            }
            records.append(record)
            manifest.append({
                "file": file.relative_to(ROOT).as_posix(),
                "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
            })
            for field in FIELDS:
                expected, actual = refs[field], predicted(profile, field)
                exact = expected == actual if field in {"email", "phone"} else (
                    tokens(expected) == tokens(actual)
                )
                field_rows.append({
                    "jd_id": directory.name,
                    "cv_file": file.name,
                    "field": field,
                    "reference_source": "automatic_literal_heading_reader",
                    "reference": expected,
                    "prediction": actual,
                    "exact_normalized_content": exact,
                })
                # Counterfactual deletion measures false field detection, not human accuracy.
                if field in {"email", "phone"}:
                    pattern = (
                        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}" if field == "email"
                        else r"\b0\d{2,3}[ .-]?\d{3}[ .-]?\d{3,4}\b"
                    )
                    altered = re.sub(pattern, "", raw)
                else:
                    if blocks.get(field) and blocks[field] not in raw:
                        raise ValueError(f"Deletion target not present: {file.name} {field}")
                    altered = raw.replace(blocks[field], "", 1) if blocks.get(field) else raw
                absent = not predicted(extract_cv_profile(altered), field).strip()
                negative_rows.append({
                    "jd_id": directory.name,
                    "cv_file": file.name,
                    "removed_field": field,
                    "intervention": "delete_content" if expected else "already_absent",
                    "remains_absent": absent,
                })
    write_csv(OUT / "field_content_80.csv", field_rows)
    write_csv(OUT / "field_deletion_480.csv", negative_rows)
    default_scores = [
        float(match_profiles(r["cv"], r["jd"], as_of=AS_OF)["overall_score"] or 0)
        for r in records
    ]
    raw_match_tier = skill_matching.match_tier
    sensitivity = {}
    configs = [
        ("default", 1.0, 0.8, 10.0, True),
        ("semantic_060", 1.0, 0.6, 10.0, True),
        ("semantic_100", 1.0, 1.0, 10.0, True),
        ("normalized_080_scale", 0.8, 0.8, 10.0, True),
        ("project_bonus_000", 1.0, 0.8, 0.0, True),
        ("project_bonus_005", 1.0, 0.8, 5.0, True),
        ("project_bonus_015", 1.0, 0.8, 15.0, True),
        ("semantic_globally_disabled", 1.0, 0.8, 10.0, False),
    ]
    prediction_rows = []
    for name, normalized_scale, semantic_confidence, project_bonus, semantic_enabled in configs:
        def adjusted(
            jd_skill: str,
            cv_skill: str,
            *,
            enable_semantic: bool = True,
            _semantic_confidence: float = semantic_confidence,
            _normalized_scale: float = normalized_scale,
            _semantic_enabled: bool = semantic_enabled,
        ):
            result = raw_match_tier(
                jd_skill, cv_skill, enable_semantic=enable_semantic and _semantic_enabled
            )
            if result is None:
                return None
            tier, confidence = result
            if tier == "semantic":
                return tier, _semantic_confidence
            if tier == "normalized":
                return tier, round(confidence * _normalized_scale, 4)
            return result

        with (
            patch.object(skill_matching, "match_tier", adjusted),
            patch.object(job_alignment, "match_tier", adjusted),
            patch.object(matching, "match_tier", adjusted),
            patch.object(matching, "PROJECT_BONUS_MAX", project_bonus),
        ):
            scores = [
                float(match_profiles(r["cv"], r["jd"], as_of=AS_OF,
                                     config=MatchConfig())["overall_score"] or 0)
                for r in records
            ]
        sensitivity[name] = {
            **rank_metrics(records, scores),
            "spearman_vs_default_pooled": spearman_rho(scores, default_scores),
            "changed_score_count": sum(a != b for a, b in zip(scores, default_scores)),
        }
        prediction_rows.extend({
            "configuration": name,
            "jd_id": record["jd_id"],
            "cv_file": record["cv_file"],
            "score": score,
            "existing_reference_rating": record["rating"],
        } for record, score in zip(records, scores))
    write_csv(OUT / "parameter_predictions.csv", prediction_rows)
    baseline = json.loads((ROOT / "evaluation_results/benchmark_summary.json").read_text(
        encoding="utf-8"
    ))["ranking_macro_average"]["proposed"]
    reproduced = (
        sensitivity["default"]["spearman_macro"] == baseline["spearman"]
        and sensitivity["default"]["ndcg5_macro"] == baseline["ndcg_at_5"]
    )
    if not reproduced:
        raise ValueError("Default metrics differ from the existing benchmark; investigate first.")
    summary = {
        "evaluation_source": "automated_validation_not_human_review",
        "as_of": AS_OF.isoformat(),
        "n_cvs": len(records),
        "reproduced_original_default_metrics": reproduced,
        "human_ratings_sha256": hashlib.sha256(
            (ROOT / "evaluation_results/human_ratings.csv").read_bytes()
        ).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "n_deleted_field_cases": sum(row["intervention"] == "delete_content"
                                     for row in negative_rows),
        "n_already_absent_cases": sum(row["intervention"] == "already_absent"
                                      for row in negative_rows),
        "content_comparison": "email/phone exact values; other fields token multiset equality",
        "field_content_pct": {
            field: round(100 * sum(row["exact_normalized_content"]
                                   for row in field_rows if row["field"] == field)
                         / len(records), 2) for field in FIELDS
        },
        "deletion_absence_pct": {
            field: round(100 * sum(row["remains_absent"]
                                   for row in negative_rows if row["removed_field"] == field)
                         / len(records), 2) for field in FIELDS
        },
        "parameter_sensitivity": sensitivity,
        "limitations": [
            "Automatic reference depends on explicit dataset headings and shared text reading.",
            "Token multiset equality tests content preservation, not correctness of subfields.",
            "Deletion cases are derived controls, not 480 independent new CVs.",
            "Existing ranking ratings are loaded unchanged; no human labels are generated.",
            "No independent held-out sample or human evidence review was performed here.",
        ],
    }
    (OUT / "validation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT / "dataset_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
