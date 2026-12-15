"""Compatibility entry point for the validated v2 experiment pipeline.

No branch generates human ratings or human evidence verdicts.
"""
from scripts.evaluation_metrics import (  # noqa: F401
    cohens_kappa,
    kendall_tau_b,
    ndcg_at_k,
    precision_at_k,
    spearman_rho,
)
from scripts.reproduce import main

if __name__ == "__main__":
    raise SystemExit(main())
