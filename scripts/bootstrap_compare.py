"""Recompute uncertainty from raw independent annotations and keyed scores."""

import argparse
import math
from pathlib import Path

from scripts.evaluation_data import (
    AnnotationError,
    _indexed,
    key,
    load_dataset,
    load_ratings,
    read_csv,
    write_json,
)
from scripts.evaluation_metrics import bootstrap_queries
from scripts.reproduce import ROOT, summarize_ranking


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels-dir", type=Path, default=ROOT / "labeling_kit/current_dataset")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "CV_JD_Dataset")
    parser.add_argument("--scores", type=Path, default=ROOT / "evaluation_results/v2/development/scores.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation_results/verified_labels/intervals.json")
    parser.add_argument("--iterations", type=int, default=2000)
    args = parser.parse_args(argv)
    try:
        records, _ = load_dataset(args.data_dir)
        ratings = load_ratings(args.labels_dir, records)
        table = _indexed(read_csv(args.scores), ("jd_id", "cv_file"))
        if set(table) != {key(r) for r in records}:
            raise AnnotationError("Scores do not match the exact current CV manifest")
        values = {}
        for system in ("proposed", "keyword", "tfidf", "sbert"):
            scores = [table[key(r)].get(system, "") for r in records]
            if any(score == "" for score in scores):
                if system == "proposed":
                    raise AnnotationError("Missing proposed scores")
                continue
            values[system] = [float(score) for score in scores]
            if not all(math.isfinite(score) for score in values[system]):
                raise AnnotationError("Scores must be finite")
        result = bootstrap_queries(summarize_ranking(records, values, ratings),
                                   iterations=args.iterations)
    except (ValueError, FileNotFoundError) as error:
        parser.exit(2, f"Invalid evaluation input: {error}\n")
    write_json(args.output, result)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
