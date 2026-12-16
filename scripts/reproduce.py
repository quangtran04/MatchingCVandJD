"""Reproduce v2 diagnostics and, only with validated annotations, official metrics."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
from collections import Counter
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path

from app.application.baselines import (
    score_keyword_baseline,
    score_sbert_batch,
    score_tfidf_fulltext_batch,
)
from app.application.job_alignment import compare_job_description
from app.application.matching import MatchConfig, match_profiles
from app.application.skill_matching import canonical_skill, taxonomy
from scripts.evaluation_data import (
    AnnotationError,
    digest,
    key,
    load_dataset,
    load_evidence,
    load_ground_truth,
    load_ratings,
    prepare_templates,
    write_csv,
    write_json,
)
from scripts.evaluation_metrics import (
    bootstrap_queries,
    cohens_kappa,
    mean_defined,
    ranking,
    spearman_rho,
)

ROOT = Path(__file__).resolve().parents[1]
AS_OF = date(2026, 11, 22)


def configurations():
    default = MatchConfig()
    cases = {"full_system": default}
    for flag in ("semantic", "one_to_one", "job_fit", "dynamic_weights", "project_bonus",
                 "context", "atomic_tasks"):
        cases[f"without_{flag}"] = replace(default, **{f"enable_{flag}": False})
    for field, values in {
        "cosine_threshold": (.7, .9), "fuzzy_threshold": (85, 98),
        "alias_confidence": (.8, 1), "semantic_confidence": (.6, 1),
        "normalized_multiplier": (.7, .95),
    }.items():
        for value in values:
            cases[f"{field}_{value}"] = replace(default, tuning=replace(default.tuning, **{field: value}))
    for field, values in {"partial_threshold": (20, 40), "strong_threshold": (70, 90),
                          "project_bonus_max": (0, 5, 15)}.items():
        for value in values:
            cases[f"{field}_{value}"] = replace(default, **{field: value})
    for values in ((25, 25, 25, 25), (50, 30, 10, 10), (30, 45, 15, 10),
                   (35, 35, 20, 10), (35, 30, 15, 20)):
        cases["weights_" + "_".join(map(str, values))] = replace(default, weights={
            k: v / 100 for k, v in zip(
                ("job_fit", "skill_match", "experience_match", "education_match"), values
            )})
    return cases


def evaluate_challenges(config=None):
    cases = json.loads((ROOT / "tests/data/challenge_cases.json").read_text(encoding="utf-8"))
    cfg, output = config or MatchConfig(), []
    for case in cases["cases"]:
        result = compare_job_description(
            {"experience": [{"title": "Synthetic role", "details": case["evidence"]}]},
            {"job_description": {"responsibilities": [case["task"]]}},
            enable_semantic=cfg.enable_semantic, enable_one_to_one=cfg.enable_one_to_one,
            enable_context=cfg.enable_context, enable_atomic_tasks=cfg.enable_atomic_tasks,
            tuning=cfg.tuning, partial_threshold=cfg.partial_threshold,
            strong_threshold=cfg.strong_threshold,
        )
        actual = result[0]["status"] if result else "no_task"
        passed = actual != "strong" if case["expect"] == "not_strong" else actual == case["expect"]
        output.append({**case, "actual": actual, "score": result[0]["score"] if result else None,
                       "passed": passed})
    return output


def _normal(value):
    if isinstance(value, str):
        return " ".join(value.casefold().split())
    if isinstance(value, list):
        return sorted((_normal(v) for v in value), key=lambda v: json.dumps(v, sort_keys=True))
    if isinstance(value, dict):
        return {k: _normal(v) for k, v in value.items() if v not in ("", None)}
    return value


def extraction_metrics(records, gold):
    details, tp, fp, fn, covered, total = [], 0, 0, 0, 0, 0
    for record in records:
        if key(record) not in gold:
            continue
        expected, predicted = gold[key(record)], record["cv"]
        fields = {field: _normal(expected.get(field)) == _normal(predicted.get(field))
                  for field in expected}
        # Personal values are measured separately; names alone cannot hide a wrong phone/email.
        for field in ("name", "email", "phone", "location"):
            fields[f"personal_info.{field}"] = _normal(expected["personal_info"].get(field, "")) == (
                _normal(predicted["personal_info"].get(field, ""))
            )
        fields["personal_info"] = all(
            fields[f"personal_info.{field}"] for field in ("name", "email", "phone", "location")
        )
        a = {_normal(v) for v in expected["skills"]}
        b = {_normal(v) for v in predicted["skills"]}
        covered += sum(canonical_skill(v) in taxonomy()["skills"] for v in expected["skills"])
        total += len(expected["skills"])
        tp += len(a & b)
        fp += len(b - a)
        fn += len(a - b)
        details.append({"jd_id": record["jd_id"], "cv_file": record["cv_file"],
                        "language": _language(record), "format": record["path"].suffix,
                        **fields})
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    breakdown = {}
    fields = [f for f in details[0] if f not in {"jd_id", "cv_file", "language", "format"}]
    for axis in ("language", "format"):
        breakdown[axis] = {}
        for value in sorted({row[axis] for row in details}):
            subset = [row for row in details if row[axis] == value]
            breakdown[axis][value] = {"n": len(subset), "field_exact_accuracy": {
                field: sum(row[field] for row in subset) / len(subset) for field in fields}}
    return {"n_cvs": len(details), "reference_source": "independent_human_annotations",
            "breakdown": breakdown,
            "taxonomy_gold_skill_mention_coverage": covered / total if total else None,
            "taxonomy_covered_total": [covered, total],
            "field_exact_accuracy": {f: sum(row[f] for row in details) / len(details)
                                     for f in details[0] if f not in {
                                         "jd_id", "cv_file", "language", "format"}},
            "skill_tp_fp_fn": [tp, fp, fn], "skill_precision": precision,
            "skill_recall": recall, "skill_f1": (
                2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None)}, details


def _language(record):
    value = record["cv_file"].rsplit("_", 1)[-1].split(".")[0]
    return value if value in {"vi", "en", "bi"} else "unknown"


def summarize_ranking(records, values, ratings):
    truth = {key(row): row["avg_human_score"] for row in ratings}
    result = {}
    for jd_id in sorted({r["jd_id"] for r in records}):
        indices = [i for i, r in enumerate(records) if r["jd_id"] == jd_id]
        result[jd_id] = {system: ranking(
            [scores[i] for i in indices], [truth[key(records[i])] for i in indices]
        ) for system, scores in values.items() if all(scores[i] is not None for i in indices)}
    return result


def agreement(ratings):
    a, b = [r["rater_1"] for r in ratings], [r["rater_2"] for r in ratings]
    return {"n": len(a), "cohen_kappa": cohens_kappa(a, b),
            "weighted_kappa": cohens_kappa(a, b, quadratic=True),
            "spearman": spearman_rho(a, b),
            "exact_agreement": sum(x == y for x, y in zip(a, b)) / len(a),
            "needs_adjudication": [key(r) for r in ratings if r["needs_adjudication"]]}


def evaluate_split(name, records, jds, labels_dir, output, args):
    output.mkdir(parents=True, exist_ok=True)
    # Remove only derived, label-dependent products from a previous run. A pending
    # rerun must never leave an old 'verified' result beside its new summary.
    for filename in ("verified_human_ratings.csv", "ranking_errors.csv",
                     "extraction_per_cv.csv", "evidence_reviewed.csv"):
        (output / filename).unlink(missing_ok=True)
    status = {"split": name, "n_cvs": len(records), "n_jds": len(jds),
              "as_of": AS_OF.isoformat(), "pending": {}, "ranking": None,
              "extraction": None, "human_evidence": None}
    reports = [match_profiles(r["cv"], r["jd"], as_of=AS_OF) for r in records]
    prepare_templates(labels_dir, records, reports)
    values = {"proposed": [r["overall_score"] for r in reports], "keyword": [], "tfidf": [],
              "sbert": [None] * len(records)}
    tfidf, sbert = {}, {}
    sbert_status = "skipped_explicitly" if args.skip_sbert else "complete"
    for jd_id, jd in jds.items():
        indices = [i for i, r in enumerate(records) if r["jd_id"] == jd_id]
        texts = [records[i]["text"] for i in indices]
        for i, score in zip(indices, score_tfidf_fulltext_batch(jd["text"], texts)):
            tfidf[i] = score
        if not args.skip_sbert:
            try:
                for i, score in zip(indices, score_sbert_batch(jd["text"], texts)):
                    sbert[i] = score
            except (ImportError, OSError) as error:
                sbert_status = f"unavailable: {type(error).__name__}"
    values["tfidf"] = [tfidf[i] for i in range(len(records))]
    values["keyword"] = [score_keyword_baseline(r["text"], r["jd"]) for r in records]
    values["sbert"] = [sbert.get(i) for i in range(len(records))]
    status["baseline_sbert"] = sbert_status
    score_rows = [{"jd_id": r["jd_id"], "cv_file": r["cv_file"],
                   **{s: v[i] for s, v in values.items()}} for i, r in enumerate(records)]
    write_csv(output / "scores.csv", score_rows)
    write_json(output / "manifest.json", [{k: r[k] for k in (
        "jd_id", "cv_file", "sha256", "text_sha256", "jd_sha256")} for r in records])
    # Suggestions are explicitly model outputs, never an independent evaluation target.
    write_csv(output / "automated_suggestions_NOT_HUMAN.csv", [{
        "jd_id": r["jd_id"], "cv_file": r["cv_file"],
        "suggested_score_1_5": max(1, min(5, 1 + int((reports[i]["overall_score"] or 0) / 25))),
        "source": "automated_system_score_bucket", "needs_human_review": True,
    } for i, r in enumerate(records)])
    ratings = None
    try:
        ratings = load_ratings(labels_dir, records)
        status["agreement"] = agreement(ratings)
        status["ranking"] = summarize_ranking(records, values, ratings)
        status["ranking_macro"] = {
            system: {metric: mean_defined(
                group[system][metric] for group in status["ranking"].values() if system in group
            ) for metric in (
                "spearman", "kendall", "ndcg_at_5",
                "precision_at_1", "precision_at_3", "precision_at_5",
            )}
            for system in values
        }
        status["confidence_intervals"] = bootstrap_queries(
            status["ranking"], iterations=args.bootstrap, seed=args.seed
        )
        write_csv(output / "verified_human_ratings.csv", ratings)
        write_csv(output / "ranking_errors.csv", [{**score,
            "human_score": ratings_by_key[key(score)]["avg_human_score"],
            "absolute_scaled_error": abs((score["proposed"] or 0) / 25 + 1 -
                                         ratings_by_key[key(score)]["avg_human_score"])}
            for ratings_by_key in [{key(r): r for r in ratings}]
            for score in score_rows])
    except (AnnotationError, FileNotFoundError) as error:
        status["pending"]["human_ratings"] = str(error)
    try:
        gold = load_ground_truth(Path(labels_dir) / "extraction_ground_truth.jsonl", records,
                                 minimum=50 if name == "development" else len(records))
        status["extraction"], details = extraction_metrics(records, gold)
        write_csv(output / "extraction_per_cv.csv", details)
    except (AnnotationError, FileNotFoundError) as error:
        status["pending"]["extraction_ground_truth"] = str(error)
    try:
        reviewed = load_evidence(labels_dir, records)
        current = {(r["jd_id"], r["cv_file"], task["jd_text"], task["cv_evidence"])
                   for r, report in zip(records, reports)
                   for task in report["responsibility_matches"]}
        if any((r["jd_id"], r["cv_file"], r["jd_task"], r["cv_evidence"]) not in current
               for r in reviewed):
            raise AnnotationError("Frozen evidence is from a different matcher output")
        a, b = [r["rater_1"] for r in reviewed], [r["rater_2"] for r in reviewed]
        mapping = {"sai": 0, "mot_phan": 1, "dung": 2}
        status["human_evidence"] = {"n": len(a),
            "rater_1_correct_rate": a.count("dung") / len(a),
            "rater_2_correct_rate": b.count("dung") / len(b),
            "both_correct_rate": sum(x == y == "dung" for x, y in zip(a, b)) / len(a),
            "cohen_kappa": cohens_kappa([mapping[x] for x in a], [mapping[x] for x in b])}
        write_csv(output / "evidence_reviewed.csv", reviewed)
    except (AnnotationError, FileNotFoundError) as error:
        status["pending"]["evidence_review"] = str(error)
    if name == "development":
        trials, trial_scores = {}, []
        for label, cfg in configurations().items():
            print(f"Development configuration: {label}", flush=True)
            scores = [match_profiles(r["cv"], r["jd"], as_of=AS_OF, config=cfg)["overall_score"]
                      for r in records]
            entry = {"config": asdict(cfg), "mean_score": mean_defined(scores),
                     "changed_cv_count": sum(a != b for a, b in zip(scores, values["proposed"])),
                     "development_challenge_passes": sum(r["passed"] for r in evaluate_challenges(cfg))}
            if ratings:
                entry["ranking"] = summarize_ranking(records, {"proposed": scores}, ratings)
            trials[label] = entry
            trial_scores.extend({"configuration": label, "jd_id": r["jd_id"],
                                 "cv_file": r["cv_file"], "score": score}
                                for r, score in zip(records, scores))
        write_json(output / "ablation_and_sensitivity.json", trials)
        write_csv(output / "configuration_scores.csv", trial_scores)
        challenges = evaluate_challenges()
        write_csv(output / "challenge_errors.csv", challenges)
        status["development_challenges"] = {"n": len(challenges),
                                            "passed": sum(r["passed"] for r in challenges),
                                            "label_source": "authored_not_human"}
    if sbert_status != "complete":
        status["pending"]["baseline_sbert"] = sbert_status
    status["complete"] = not status["pending"]
    write_json(output / "summary.json", status)
    return status


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "CV_JD_Dataset")
    parser.add_argument("--labels-dir", type=Path, default=ROOT / "labeling_kit/current_dataset")
    parser.add_argument("--holdout-dir", type=Path, default=ROOT / "CV_JD_Holdout")
    parser.add_argument("--holdout-labels-dir", type=Path, default=ROOT / "labeling_kit/holdout")
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation_results/v2")
    parser.add_argument("--bootstrap", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--skip-sbert", action="store_true")
    parser.add_argument("--allow-pending", action="store_true")
    args = parser.parse_args(argv)
    records, jds = load_dataset(args.data_dir)
    if len(records) != 80 or len(jds) != 4 or set(Counter(r["jd_id"] for r in records).values()) != {20}:
        parser.error("Development data must contain 4 JDs x 20 CVs")
    overall = {"matcher_version": "2.0.0", "official_results_complete": False,
               "configuration": asdict(MatchConfig()), "seed": args.seed,
               "python": platform.python_version(), "tie_policy": "expected_gain_over_tied_blocks",
               "packages": {name: importlib.metadata.version(name)
                            for name in ("fastapi", "pydantic", "pymupdf", "python-docx", "rapidfuzz")},
               "source_hashes": {p.relative_to(ROOT).as_posix(): digest(p)
                                 for folder in (ROOT / "app/application", ROOT / "scripts")
                                 for p in sorted(folder.glob("*.py"))}}
    print("Running development diagnostics (labels are not generated)...", flush=True)
    overall["development"] = evaluate_split("development", records, jds, args.labels_dir,
                                             args.output / "development", args)
    held, held_jds = load_dataset(args.holdout_dir,
                                  development_hashes={r["text_sha256"] for r in records})
    if len(held) == 20:
        overall["holdout"] = evaluate_split("holdout", held, held_jds, args.holdout_labels_dir,
                                            args.output / "holdout", args)
    else:
        overall["holdout"] = {"complete": False, "status": "pending_20_heldout_cvs",
                              "available": len(held), "required": 20}
    overall["official_results_complete"] = overall["development"]["complete"] and (
        overall["holdout"]["complete"])
    for name, folder in (("development", args.labels_dir), ("holdout", args.holdout_labels_dir)):
        overall[f"{name}_annotation_hashes"] = {
            p.name: digest(p) for p in sorted(folder.glob("*")) if p.is_file()
        } if folder.exists() else {}
    write_json(args.output / "run_status.json", overall)
    print(json.dumps({"official_results_complete": overall["official_results_complete"],
                      "development_pending": overall["development"]["pending"],
                      "holdout": overall["holdout"].get("status", "evaluated")}, indent=2))
    return 0 if overall["official_results_complete"] or args.allow_pending else 2


if __name__ == "__main__":
    raise SystemExit(main())
