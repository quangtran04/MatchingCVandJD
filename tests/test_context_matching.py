from datetime import date

from app.application.job_extraction import extract_job_profile
from app.application.matching import MatchConfig, match_profiles
from app.application.profile_extraction import extract_cv_profile
from app.application.skill_matching import skill_mentions


def report(details, task="Triển khai Docker.", skills="", config=None):
    cv = extract_cv_profile(
        f"Ứng viên mẫu\nSKILLS\n{skills}\nEXPERIENCE\nDeveloper | Example\n"
        f"01/2024 - Present\n- {details}"
    )
    jd = extract_job_profile(f"RESPONSIBILITIES\n- {task}\nREQUIREMENTS\nDocker")
    return match_profiles(cv, jd, as_of=date(2026, 11, 22), config=config)


def test_negated_skill_does_not_satisfy_requirement_or_job_task():
    result = report("Chưa từng triển khai Docker.")
    assert result["skill_match"] == 0
    assert result["responsibility_matches"][0]["status"] == "unverified"


def test_contrast_limits_negation_scope():
    result = report("Chưa dùng Docker nhưng đã triển khai Kubernetes.")
    assert not any(m["canonical_cv"] == "Docker" for m in result["matched_skills"])


def test_course_knowledge_is_not_full_work_evidence():
    result = report("Đã học cách triển khai Docker trong khóa học.")
    assert result["job_fit"] < 80


def test_missing_half_of_compound_task_is_not_strong():
    result = report("Developed REST APIs.", "Develop REST APIs; write unit tests.")
    task = result["responsibility_matches"][0]
    assert task["score"] < 80
    assert len(task["subtasks"]) == 2


def test_negated_project_has_no_bonus():
    cv = {"projects": [{"title": "Lab", "details": "Did not deploy Docker."}]}
    jd = {"requirements": {"mandatory_skills": ["Docker"]}}
    result = match_profiles(cv, jd)
    assert result["project_bonus_points"] == 0
    assert result["skill_match"] == 0


def test_semantic_ablation_reaches_job_fit_branch():
    cv = {"experience": [{"title": "Dev", "details": "Built PostgreSQL services."}]}
    jd = {"job_description": {"responsibilities": ["Build Relational Database services."]}}
    full = match_profiles(cv, jd)
    off = match_profiles(cv, jd, config=MatchConfig(enable_semantic=False))
    assert full["job_fit"] > off["job_fit"]


def test_vietnamese_skill_alias_can_be_accentless():
    accented = skill_mentions("cơ sở dữ liệu quan hệ")
    plain = skill_mentions("co so du lieu quan he")
    assert accented and plain
    assert accented[0]["canonical"] == plain[0]["canonical"]


def test_extraction_preserves_bullet_boundaries_for_evidence():
    cv = extract_cv_profile("EXPERIENCE\nDeveloper | Example\n- Built REST APIs\n- Wrote tests")
    assert "\n" in cv["experience"][0]["details"]
