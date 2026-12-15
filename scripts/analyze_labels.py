"""Validate independently filled worksheets before producing any reference scores."""

import argparse
from pathlib import Path

from scripts.evaluation_data import (
    AnnotationError,
    load_dataset,
    load_evidence,
    load_ratings,
    write_csv,
    write_json,
)
from scripts.evaluation_metrics import cohens_kappa
from scripts.reproduce import ROOT, agreement


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels-dir", type=Path, default=ROOT / "labeling_kit/current_dataset")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "CV_JD_Dataset")
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation_results/verified_labels")
    args = parser.parse_args(argv)
    records, _ = load_dataset(args.data_dir)
    try:
        ratings = load_ratings(args.labels_dir, records)
        evidence = load_evidence(args.labels_dir, records)
    except (AnnotationError, FileNotFoundError) as error:
        parser.exit(2, f"Annotations are incomplete or invalid: {error}\n")
    # Validate every input before writing any 'verified' output.
    write_csv(args.output / "human_ratings_real.csv", ratings)
    write_csv(args.output / "evidence_reviewed.csv", evidence)
    mapped = {"sai": 0, "mot_phan": 1, "dung": 2}
    write_json(args.output / "agreement.json", {
        "fitness": agreement(ratings),
        "evidence_kappa": cohens_kappa([mapped[r["rater_1"]] for r in evidence],
                                        [mapped[r["rater_2"]] for r in evidence]),
        "evidence_n": len(evidence),
    })
    print("Validated both independent rater files and frozen evidence pairs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
