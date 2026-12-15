import json
from pathlib import Path

import pytest

from scripts.evaluation_data import (
    AnnotationError,
    load_ground_truth,
    load_ratings,
    write_csv,
)
from scripts.evaluation_metrics import bootstrap_queries, ndcg_at_k, ranking, spearman_rho


def test_tied_ranking_is_invariant_to_input_order():
    first = ndcg_at_k([10, 10, 10, 10], [1, 2, 4, 5], 2)
    second = ndcg_at_k([10, 10, 10, 10], [5, 4, 2, 1], 2)
    assert first == pytest.approx(second)
    assert 0 < first < 1


def test_constant_reference_has_undefined_correlation():
    assert spearman_rho([1, 2, 3], [4, 4, 4]) is None


def test_paired_query_intervals_do_not_claim_significance_with_four_queries():
    data = {str(i): {"proposed": ranking([2, 1], [5, 1]),
                     "keyword": ranking([1, 2], [5, 1])} for i in range(4)}
    result = bootstrap_queries(data, iterations=100)
    assert result["n_queries"] == 4
    assert result["metrics"]["ndcg_at_5"]["keyword"]["paired_query_sign_permutation_p"] == .125


def _record():
    return {"jd_id": "JD01", "cv_file": "CV01.txt", "sha256": "cv-hash",
            "jd_sha256": "jd-hash"}


def _row(score="3", source="human", reviewer="rater1"):
    return {"jd_id": "JD01", "cv_file": "CV01.txt", "cv_sha256": "cv-hash",
            "jd_sha256": "jd-hash", "score_1_5": score, "source": source, "reviewer": reviewer}


def test_blank_or_automated_labels_are_never_human_ground_truth(tmp_path):
    write_csv(tmp_path / "rater_1_labels.csv", [_row(source="automated")])
    write_csv(tmp_path / "rater_2_labels.csv", [_row(reviewer="rater2")])
    with pytest.raises(AnnotationError, match="Human annotations"):
        load_ratings(tmp_path, [_record()])
    write_csv(tmp_path / "rater_1_labels.csv", [_row(score="")])
    with pytest.raises(AnnotationError, match="Missing/invalid human score"):
        load_ratings(tmp_path, [_record()])


def test_duplicate_or_stale_labels_are_rejected(tmp_path):
    write_csv(tmp_path / "rater_1_labels.csv", [_row(), _row()])
    write_csv(tmp_path / "rater_2_labels.csv", [_row(reviewer="rater2")])
    with pytest.raises(AnnotationError, match="duplicated"):
        load_ratings(tmp_path, [_record()])
    row = _row()
    row["cv_sha256"] = "old-version"
    write_csv(tmp_path / "rater_1_labels.csv", [row])
    with pytest.raises(AnnotationError, match="Stale"):
        load_ratings(tmp_path, [_record()])


def test_completed_raters_are_joined_by_identity_not_file_order(tmp_path):
    write_csv(tmp_path / "rater_1_labels.csv", [_row(score="5")])
    write_csv(tmp_path / "rater_2_labels.csv", [_row(score="3", reviewer="rater2")])
    assert load_ratings(tmp_path, [_record()])[0]["avg_human_score"] == 4


def test_missing_ground_truth_is_not_automatically_filled(tmp_path):
    row = {**_row(), "expected": None}
    file = Path(tmp_path) / "ground_truth.jsonl"
    file.write_text(json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(AnnotationError, match="have 0"):
        load_ground_truth(file, [_record()], minimum=1)


def test_undefined_proposed_correlation_does_not_break_baseline_interval():
    data = {"JD01": {"proposed": ranking([1, 1], [1, 5]),
                     "keyword": ranking([1, 2], [1, 5])}}
    result = bootstrap_queries(data, iterations=100)
    assert result["metrics"]["spearman"]["proposed"]["ci95"] is None
    assert result["metrics"]["spearman"]["keyword"]["mean"] == 1
    assert "paired_delta_ci95" not in result["metrics"]["spearman"]["keyword"]


def test_heldout_rejects_a_renamed_development_cv(tmp_path):
    import hashlib

    from scripts.evaluation_data import load_dataset

    folder = tmp_path / "JD01"
    (folder / "CVs").mkdir(parents=True)
    (folder / "JD.txt").write_text("Python developer", encoding="utf-8")
    (folder / "CVs/renamed.txt").write_text("Python   developer\n", encoding="utf-8")
    seen = {hashlib.sha256(b"python developer").hexdigest()}
    with pytest.raises(AnnotationError, match="Duplicate CV content"):
        load_dataset(tmp_path, development_hashes=seen)


def test_invalid_experiment_parameters_fail_early():
    from app.application.matching import MatchConfig
    from app.application.scoring_config import SkillTuning

    for parameters in ({"partial_threshold": 90, "strong_threshold": 80},
                       {"project_bonus_max": float("nan")},
                       {"weights": {"unknown": .5}}):
        with pytest.raises(ValueError):
            MatchConfig(**parameters)
    with pytest.raises(ValueError):
        SkillTuning(cosine_threshold=float("nan"))
