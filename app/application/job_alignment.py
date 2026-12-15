"""Compare each JD responsibility with concrete CV work and project evidence."""

from __future__ import annotations

import re

from app.application.evidence_context import clauses, evidence_level, fold
from app.application.nlp_text import tfidf_cosine, tokenize
from app.application.requirement_evidence import TASK_START
from app.application.scoring_config import SkillTuning
from app.application.skill_matching import assign_skills, requirements_from_lines, skill_mentions

ACTION_PATTERNS = {
    "research": r"nghien cuu|thu nghiem|research|experiment|explor|investigat",
    "build": r"xay dung|phat trien|lap trinh|thiet ke|build|built|develop|implement|creat|design|automate|automated",
    "train": r"huan luyen|fine tuning|finetun|train",
    "integrate": r"tich hop|ket noi|integrat|connect",
    "data": r"thu thap|tien xu ly|xu ly du lieu|preprocess|data processing|prepare data|parsing|chunking|truy van|query|queries|index",
    "evaluate": r"danh gia|kiem thu|review|test|evaluat|benchmark|track|defect|bug|quality|chat luong|bao dam|dam bao|ensure",
    "deploy": r"trien khai|van hanh|quan tri|dong goi|thiet lap|deploy|operat|provision|administer|run|running|manage|set up|setup|bao tri|maintain",
    "optimize": r"toi uu|hieu nang|optimi[zs]|performance|reduc|giam|improv|nang cao|bao mat|security|san sang|availability|on dinh",
    "monitor": r"giam sat|canh bao|su co|monitor|alert|incident|observab",
    "document": r"viet tai lieu|bao cao|document|report",
    "collaborate": r"phoi hop|lam viec nhom|collaborat|teamwork|agile|scrum",
}
CONTENT_STOPWORDS = {
    "and",
    "are",
    "build",
    "built",
    "cho",
    "cua",
    "cac",
    "develop",
    "duoc",
    "for",
    "from",
    "he",
    "ho",
    "lam",
    "nghien",
    "research",
    "the",
    "this",
    "thi",
    "toi",
    "trong",
    "with",
    "you",
    "your",
    "xay",
    "ve",
    "voi",
    "ung",
    "dung",
    "can",
    "co",
    "ky",
    "nang",
    "tham",
    "gia",
    "tro",
    "phat",
    "trien",
    "su",
    "viec",
    "cong",
}

DOMAIN_TERMS = {
    "documentation": r"tai lieu|documentation|documents?|docs",
    "testing": r"kiem thu|tests?|testing",
    "performance": r"hieu nang|performance|latency|response time",
    "interface": r"giao dien|interfaces?|frontend",
    "incident": r"su co|incidents?",
    "team": r"lam viec nhom|teams?|phoi hop|collaborat",
}


def _domain_terms(text: str) -> set[str]:
    value = fold(text)
    return {key for key, pattern in DOMAIN_TERMS.items()
            if re.search(r"\b(?:" + pattern + r")", value)}


def _actions(text: str) -> set[str]:
    normalized = " ".join(tokenize(text))
    return {name for name, pattern in ACTION_PATTERNS.items()
            if re.search(r"\b(?:" + pattern + r")", normalized)}


def _content_tokens(text: str) -> set[str]:
    return {
        token
        for token in tokenize(text)
        if (len(token) >= 3 or token == "ai") and token not in CONTENT_STOPWORDS
    } | _domain_terms(text)


def _task_lines(jd_profile: dict) -> list[str]:
    description = jd_profile.get("job_description") or {}
    lines = description.get("responsibilities") or []
    if not lines and description.get("description"):
        lines = re.split(r"(?<=[.!?;])\s+|\n+", description["description"])
    found = []
    seen = set()
    for line in lines:
        clean = re.sub(r"^[•\-–*]+\s*", "", str(line)).strip()
        key = tuple(tokenize(clean))
        if (
            not key
            or key in seen
            or not (
                TASK_START.search(clean)
                or re.search(fold(TASK_START.pattern), fold(clean), re.IGNORECASE)
                or re.match(r"^(?:you will|bạn sẽ)\b", clean, re.IGNORECASE)
            )
        ):
            continue
        seen.add(key)
        found.append(clean)
    return found


def _cv_sources(cv_profile: dict) -> list[dict[str, str]]:
    sources = []
    for section in ("experience", "projects"):
        for entry in cv_profile.get(section, []) or []:
            if not isinstance(entry, dict):
                continue
            title = str(entry.get("title") or "").strip()
            details = str(entry.get("details") or "").strip()
            fragments = clauses(details)
            for fragment in fragments or ([title] if title else []):
                sources.append(
                    {
                        "section": "Experience" if section == "experience" else "Projects",
                        "text": f"{title}. {fragment}"
                        if section == "projects" and title and title != fragment
                        else fragment,
                        "evidence": f"{title} | {fragment}"
                        if title and title != fragment
                        else fragment,
                    }
                )
    return sources


def _candidate(
    task: str, source: dict[str, str], corpus: tuple[str, ...], *,
    enable_semantic: bool = True, enable_one_to_one: bool = True,
    enable_context: bool = True, tuning: SkillTuning | None = None,
) -> dict:
    jd_skills = skill_mentions(task)
    cv_skills = skill_mentions(source["text"])
    required = requirements_from_lines([task], standalone=False)
    matched, _ = assign_skills(
        required, [], cv_skills, enable_semantic=enable_semantic,
        enable_one_to_one=enable_one_to_one, tuning=tuning,
    )
    matched_skills = [{"jd_skill": item["jd_skill"], "cv_skill": item["cv_skill"]}
                      for item in matched]
    coverage = sum(item["confidence"] for item in matched) / len(required) if required else 0.0
    level = evidence_level(source["text"]) if enable_context else 1.0
    source_actions = _actions(source["text"]) if level == 1 else set()
    shared_actions = sorted(_actions(task) & source_actions)
    action_coverage = len(shared_actions) / max(len(_actions(task)), 1)
    cosine = tfidf_cosine(task, source["text"], corpus)
    if jd_skills:
        if coverage:
            score = 0.65 * coverage + 0.25 * action_coverage + 0.1 * cosine
            if len(matched) < len(required) or action_coverage < 1:
                score = min(score, 0.79)
        else:
            # Shared work can be relevant without proving a named JD technology.
            common_content = _content_tokens(task) & _content_tokens(source["text"])
            score = 0.30 + 0.10 * cosine if shared_actions and common_content else 0.0
    else:
        common_content = _content_tokens(task) & _content_tokens(source["text"])
        shared_domain = _domain_terms(task) & _domain_terms(source["text"])
        score = 0.65 * action_coverage + 0.20 * bool(shared_domain) + 0.15 * cosine if (
            shared_actions and common_content
        ) else 0.0
    score *= level
    return {
        "score": round(min(score, 1.0) * 100, 1),
        "cv_section": source["section"],
        "cv_evidence": source["evidence"],
        "matched_skills": matched_skills,
        "shared_actions": shared_actions,
        "cosine_similarity": cosine,
        "skill_coverage": round(coverage, 4),
        "action_coverage": round(action_coverage, 4),
        "context_level": level,
    }


def _atomic_tasks(task: str) -> list[str]:
    # Only split a conjunction when the preceding verb has an object. Thus
    # "design and build APIs" stays together, "build APIs; write tests" does not.
    parts = re.split(r";\s*|,\s*(?=(?:viết|viet|kiểm thử|kiem thu|write|test|review)\b)", task,
                     flags=re.IGNORECASE)
    found = []
    for part in parts:
        candidates = re.split(
            r"\s+(?:and|và|va)\s+(?=(?:write|test|deploy|monitor|optimize|integrate|"
            r"viết|viet|triển khai|trien khai|giám sát|giam sat|tối ưu|toi uu)\b)",
            part, flags=re.IGNORECASE,
        )
        if len(candidates) > 1 and len(tokenize(candidates[0])) < 3:
            found.append(part.strip())
        else:
            found.extend(item.strip() for item in candidates if item.strip())
    return found or [task]


def compare_job_description(
    cv_profile: dict, jd_profile: dict, *, enable_semantic: bool = True,
    enable_one_to_one: bool = True, enable_context: bool = True,
    enable_atomic_tasks: bool = True, tuning: SkillTuning | None = None,
    partial_threshold: float = 30, strong_threshold: float = 80,
) -> list[dict]:
    """Rank CV evidence for each JD task; unmatched tasks retain a zero score."""
    tasks = _task_lines(jd_profile)
    sources = _cv_sources(cv_profile)
    corpus = tuple(dict.fromkeys([*tasks, *(source["text"] for source in sources)]))
    results = []
    for task in tasks:
        subtasks = []
        for atom in (_atomic_tasks(task) if enable_atomic_tasks else [task]):
            candidates = [_candidate(
                atom, source, corpus, enable_semantic=enable_semantic,
                enable_one_to_one=enable_one_to_one, enable_context=enable_context, tuning=tuning,
            ) for source in sources]
            best = max(candidates, key=lambda item: item["score"], default=None)
            if best is not None and best["score"] >= partial_threshold:
                subtasks.append({"jd_text": atom, **best})
            else:
                subtasks.append({"jd_text": atom, "score": 0.0, "cv_evidence": "",
                                 "cv_section": "", "matched_skills": [], "shared_actions": [],
                                 "cosine_similarity": 0.0})
        score = round(sum(item["score"] for item in subtasks) / len(subtasks), 1)
        supported = [item for item in subtasks if item["cv_evidence"]]
        if not supported or score < partial_threshold:
            results.append(
                {
                    "jd_text": task,
                    "status": "unverified",
                    "score": 0.0,
                    "cv_section": "",
                    "cv_evidence": "",
                    "matched_skills": [],
                    "shared_actions": [],
                    "cosine_similarity": 0.0,
                    "subtasks": subtasks,
                }
            )
        else:
            results.append({
                "jd_text": task, "status": "strong" if (
                    score >= strong_threshold and all(item["score"] >= strong_threshold
                                                     for item in subtasks)
                ) else "partial", "score": score,
                "cv_section": ", ".join(dict.fromkeys(item["cv_section"] for item in supported)),
                "cv_evidence": "\n".join(dict.fromkeys(item["cv_evidence"] for item in supported)),
                "matched_skills": [item for sub in supported for item in sub["matched_skills"]],
                "shared_actions": sorted({a for sub in supported for a in sub["shared_actions"]}),
                "cosine_similarity": max(sub["cosine_similarity"] for sub in supported),
                "subtasks": subtasks,
            })
    return results
