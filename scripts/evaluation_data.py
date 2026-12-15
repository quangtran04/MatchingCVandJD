"""Read annotations with strict identity/provenance checks. Never invent labels."""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
from pathlib import Path

from app.application.job_extraction import extract_job_profile
from app.application.profile_extraction import extract_cv_profile
from app.application.text_extraction import extract_text

PROFILE_FIELDS = ("personal_info", "summary", "skills", "experience", "education",
                  "projects", "certificates", "languages")


class AnnotationError(ValueError):
    pass


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False),
                    encoding="utf-8")


def write_csv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def key(row):
    return row["jd_id"], row["cv_file"]


def load_dataset(root, *, development_hashes=()):
    root = Path(root)
    records, jds, seen = [], {}, set()
    if not root.exists():
        return records, jds
    for directory in sorted(p for p in root.iterdir() if p.is_dir()):
        candidates = sorted(p for p in directory.iterdir()
                            if p.is_file() and p.suffix.lower() in {".txt", ".docx", ".pdf"}
                            and not p.name.startswith("~$"))
        if len(candidates) != 1:
            raise AnnotationError(f"{directory.name}: expected exactly one JD file")
        jd_file = candidates[0]
        jd_text, _ = extract_text(jd_file.read_bytes(), jd_file.name)
        jds[directory.name] = {"text": jd_text, "profile": extract_job_profile(jd_text),
                               "sha256": digest(jd_file), "file": jd_file.name}
        cv_directory = directory / "CVs"
        for file in sorted(cv_directory.iterdir()) if cv_directory.exists() else []:
            if file.suffix.lower() not in {".txt", ".docx", ".pdf"} or file.name.startswith("~$"):
                continue
            raw, _ = extract_text(file.read_bytes(), file.name)
            text_hash = hashlib.sha256(re.sub(r"\s+", " ", raw).strip().casefold().encode()).hexdigest()
            if text_hash in seen or text_hash in development_hashes:
                raise AnnotationError(f"Duplicate CV content: {directory.name}/{file.name}")
            seen.add(text_hash)
            records.append({"jd_id": directory.name, "cv_file": file.name, "path": file,
                            "sha256": digest(file), "text_sha256": text_hash, "text": raw,
                            "cv": extract_cv_profile(raw),
                            "jd": jds[directory.name]["profile"],
                            "jd_sha256": digest(jd_file)})
    return records, jds


def identity(row, record):
    if row.get("cv_sha256") != record["sha256"]:
        raise AnnotationError(f"Stale/missing CV hash: {key(record)}")
    if row.get("jd_sha256") != record["jd_sha256"]:
        raise AnnotationError(f"Stale/missing JD hash: {key(record)}")


def _indexed(rows, fields):
    result = {}
    for row in rows:
        value = tuple(row.get(field, "") for field in fields)
        if not all(value) or value in result:
            raise AnnotationError(f"Missing or duplicated annotation key: {value}")
        result[value] = row
    return result


def load_ratings(directory, records):
    expected = {key(r): r for r in records}
    files = [Path(directory) / f"rater_{i}_labels.csv" for i in (1, 2)]
    if not all(p.exists() for p in files):
        raise AnnotationError("Missing the two independently completed rater CSVs")
    tables = [_indexed(read_csv(path), ("jd_id", "cv_file")) for path in files]
    if any(set(table) != set(expected) for table in tables):
        raise AnnotationError("Rater files must match the exact current CV manifest")
    reviewers = []
    for table in tables:
        people = set()
        for k, row in table.items():
            identity(row, expected[k])
            if row.get("source") != "human" or not row.get("reviewer", "").strip():
                raise AnnotationError("Human annotations require source=human and reviewer ID")
            if row.get("score_1_5", "").strip() not in {"1", "2", "3", "4", "5"}:
                raise AnnotationError(f"Missing/invalid human score at {k}")
            people.add(row["reviewer"].strip().casefold())
        if len(people) != 1:
            raise AnnotationError("Each independent rater file must have one reviewer ID")
        reviewers.append(people.pop())
    if reviewers[0] == reviewers[1]:
        raise AnnotationError("Two independent rater IDs must be different")
    output = []
    for k in sorted(expected):
        a, b = (int(table[k]["score_1_5"]) for table in tables)
        output.append({"jd_id": k[0], "cv_file": k[1], "rater_1": a, "rater_2": b,
                       "avg_human_score": (a + b) / 2,
                       "needs_adjudication": abs(a - b) >= 2})
    return output


def load_ground_truth(path, records, minimum=50):
    path = Path(path)
    if not path.exists():
        raise AnnotationError("Missing independently annotated extraction ground truth")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines()
            if line.strip()]
    rows = _indexed(rows, ("jd_id", "cv_file"))
    expected = {key(r): r for r in records}
    if set(rows) - set(expected):
        raise AnnotationError("Unknown CV in extraction ground truth")
    complete = {}
    for k, row in rows.items():
        identity(row, expected[k])
        if row.get("expected") is None:
            continue
        if row.get("source") != "human" or not row.get("reviewer", "").strip():
            raise AnnotationError("Independent ground truth requires a human reviewer/source")
        value = row["expected"]
        if set(value) != set(PROFILE_FIELDS) or not isinstance(value["personal_info"], dict):
            raise AnnotationError(f"Ground truth schema mismatch: {k}")
        if not isinstance(value["summary"], str) or any(
            not isinstance(value[f], list) for f in PROFILE_FIELDS[2:]
        ):
            raise AnnotationError(f"Wrong field types in ground truth: {k}")
        if any(not isinstance(v, str) for f in ("skills", "languages", "certificates")
               for v in value[f]):
            raise AnnotationError(f"List of strings required: {k}")
        if any(not isinstance(v, dict) or set(v) - {"title", "date", "details"}
               or any(not isinstance(s, str) for s in v.values())
               for f in ("experience", "education", "projects") for v in value[f]):
            raise AnnotationError(f"Entry schema mismatch: {k}")
        complete[k] = value
    if len(complete) < minimum:
        raise AnnotationError(f"Need >= {minimum} independent extraction labels; have {len(complete)}")
    return complete


def load_evidence(directory, records):
    directory = Path(directory)
    snapshot = directory / "evidence_snapshot.json"
    if not snapshot.exists():
        raise AnnotationError("Missing frozen evidence snapshot")
    rows = json.loads(snapshot.read_text(encoding="utf-8"))
    originals = _indexed(rows, ("id",))
    if len(originals) < 30:
        raise AnnotationError("At least 30 reviewed evidence pairs are required")
    expected_records = {key(r): r for r in records}
    tables = [_indexed(read_csv(directory / f"evidence_rater_{i}.csv"), ("id",))
              for i in (1, 2)]
    if any(set(table) != set(originals) for table in tables):
        raise AnnotationError("Evidence raters must review the same frozen pairs")
    reviewers = []
    for table in tables:
        people = set()
        for k, row in table.items():
            original = originals[k]
            identity(original, expected_records[key(original)])
            for field in ("jd_id", "cv_file", "jd_task", "cv_section", "cv_evidence"):
                if row.get(field) != original[field]:
                    raise AnnotationError(f"Evidence payload was changed: {k}")
            if row.get("verdict") not in {"dung", "mot_phan", "sai"}:
                raise AnnotationError(f"Missing/invalid evidence verdict: {k}")
            if row.get("source") != "human" or not row.get("reviewer", "").strip():
                raise AnnotationError("Evidence annotation requires human source/reviewer")
            people.add(row["reviewer"].strip().casefold())
        if len(people) != 1:
            raise AnnotationError("Each evidence file must have one reviewer ID")
        reviewers.append(people.pop())
    if reviewers[0] == reviewers[1]:
        raise AnnotationError("Evidence reviewer IDs must be different")
    return [{**originals[k], "rater_1": tables[0][k]["verdict"],
             "rater_2": tables[1][k]["verdict"]} for k in sorted(originals)]


def prepare_templates(directory, records, reports):
    """Create missing templates only. Existing completed or partial sheets are never overwritten."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    base = [{"jd_id": r["jd_id"], "cv_file": r["cv_file"],
             "cv_path": r["path"].as_posix(), "cv_sha256": r["sha256"],
             "jd_sha256": r["jd_sha256"], "score_1_5": "", "reviewer": "",
             "source": "", "ghi_chu": ""} for r in records]
    for i in (1, 2):
        target = directory / f"rater_{i}_labels.csv"
        if not target.exists():
            shuffled = list(base)
            random.Random(100 + i).shuffle(shuffled)
            write_csv(target, shuffled)
    ground_truth = directory / "extraction_ground_truth.jsonl"
    if not ground_truth.exists():
        ground_truth.write_text("\n".join(json.dumps({
            **{k: r[k] for k in ("jd_id", "cv_file", "cv_sha256", "jd_sha256")},
            "source": "", "reviewer": "", "expected": None,
        }, ensure_ascii=False) for r in base) + "\n", encoding="utf-8")
    snapshot = directory / "evidence_snapshot.json"
    if not snapshot.exists():
        pairs = []
        for jd_id in sorted({r["jd_id"] for r in records}):
            candidates = []
            for record, report in zip(records, reports):
                if record["jd_id"] != jd_id:
                    continue
                for task in report["responsibility_matches"]:
                    if task["cv_evidence"]:
                        candidates.append({"jd_id": jd_id, "cv_file": record["cv_file"],
                                           "cv_sha256": record["sha256"],
                                           "jd_sha256": record["jd_sha256"],
                                           **{k: task[k] for k in ("jd_text", "cv_section", "cv_evidence")}})
            random.Random(7).shuffle(candidates)
            pairs.extend(candidates[:8])
        rows = [{"id": f"E{i:02}", "jd_task": p.pop("jd_text"), **p}
                for i, p in enumerate(pairs, 1)]
        write_json(snapshot, rows)
    else:
        rows = json.loads(snapshot.read_text(encoding="utf-8"))
    for i in (1, 2):
        target = directory / f"evidence_rater_{i}.csv"
        if not target.exists():
            shuffled = [{**r, "verdict": "", "reviewer": "", "source": "", "ghi_chu": ""}
                        for r in rows]
            random.Random(200 + i).shuffle(shuffled)
            if shuffled:
                write_csv(target, shuffled)
