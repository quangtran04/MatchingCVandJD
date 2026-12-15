import json
from pathlib import Path

import pytest

from app.application.job_alignment import compare_job_description

CASES = json.loads((Path(__file__).parent / "data/challenge_cases.json").read_text(
    encoding="utf-8"
))["cases"]


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_authored_development_challenge(case):
    result = compare_job_description(
        {"experience": [{"title": "Example role", "details": case["evidence"]}]},
        {"job_description": {"responsibilities": [case["task"]]}},
    )
    assert len(result) == 1
    if case["expect"] == "not_strong":
        assert result[0]["status"] != "strong"
    else:
        assert result[0]["status"] == case["expect"]
