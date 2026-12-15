from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class SkillTuning:
    cosine_threshold: float = 0.82
    fuzzy_threshold: float = 92.0
    alias_confidence: float = 0.95
    normalized_multiplier: float = 0.9
    semantic_confidence: float = 0.8

    def __post_init__(self):
        for name in ("cosine_threshold", "alias_confidence", "normalized_multiplier",
                     "semantic_confidence"):
            value = getattr(self, name)
            if not isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be finite and in [0, 1]")
        if not isfinite(self.fuzzy_threshold) or not 0 <= self.fuzzy_threshold <= 100:
            raise ValueError("fuzzy_threshold must be finite and in [0, 100]")
