"""Tie-aware ranking metrics and query-level uncertainty, using only stdlib."""

from __future__ import annotations

import itertools
import math
import random
from collections import Counter


def _average_ranks(values):
    ordered = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    start = 0
    while start < len(ordered):
        end = start + 1
        while end < len(ordered) and values[ordered[end]] == values[ordered[start]]:
            end += 1
        for index in ordered[start:end]:
            ranks[index] = (start + end + 1) / 2
        start = end
    return ranks


def spearman_rho(xs, ys):
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    a, b = _average_ranks(xs), _average_ranks(ys)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    denominator = math.sqrt(sum((v - ma) ** 2 for v in a) * sum((v - mb) ** 2 for v in b))
    return (sum((x - ma) * (y - mb) for x, y in zip(a, b)) / denominator
            if denominator else None)


def kendall_tau_b(xs, ys):
    con = dis = tx = ty = 0
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            a, b = xs[i] - xs[j], ys[i] - ys[j]
            if a == b == 0:
                continue
            if not a:
                tx += 1
            elif not b:
                ty += 1
            elif a * b > 0:
                con += 1
            else:
                dis += 1
    denominator = math.sqrt((con + dis + tx) * (con + dis + ty))
    return (con - dis) / denominator if denominator else None


def _tie_blocks(predicted):
    ordered = sorted(range(len(predicted)), key=lambda i: -predicted[i])
    for _, group in itertools.groupby(ordered, key=lambda i: predicted[i]):
        yield list(group)


def ndcg_at_k(predicted_scores, true_relevances, k=5):
    if len(predicted_scores) != len(true_relevances) or not predicted_scores:
        return None
    ideal = sum((2 ** r - 1) / math.log2(i + 2)
                for i, r in enumerate(sorted(true_relevances, reverse=True)[:k]))
    rank, dcg = 0, 0.0
    for block in _tie_blocks(predicted_scores):
        mean_gain = sum(2 ** true_relevances[i] - 1 for i in block) / len(block)
        dcg += mean_gain * sum(1 / math.log2(i + 2)
                              for i in range(rank, min(rank + len(block), k)))
        rank += len(block)
        if rank >= k:
            break
    return dcg / ideal if ideal else None


def precision_at_k(predicted_scores, true_relevances, k=5, threshold=4.0):
    if not predicted_scores:
        return None
    rank, hits = 0, 0.0
    for block in _tie_blocks(predicted_scores):
        seats = min(len(block), max(0, k - rank))
        hits += seats * sum(true_relevances[i] >= threshold for i in block) / len(block)
        rank += len(block)
        if rank >= k:
            break
    return hits / min(k, len(predicted_scores))


def cohens_kappa(r1, r2, *, quadratic=False):
    if len(r1) != len(r2) or not r1:
        return None
    labels = sorted(set(r1) | set(r2))
    if len(labels) < 2:
        return None
    a, b, pairs, n = Counter(r1), Counter(r2), Counter(zip(r1, r2)), len(r1)
    def weight(x, y):
        return ((x - y) / (labels[-1] - labels[0])) ** 2 if quadratic else float(x != y)
    observed = sum(weight(x, y) * pairs[x, y] / n for x in labels for y in labels)
    expected = sum(weight(x, y) * a[x] * b[y] / n ** 2 for x in labels for y in labels)
    return 1 - observed / expected if expected else None


def ranking(predicted, truth):
    return {"spearman": spearman_rho(predicted, truth),
            "kendall": kendall_tau_b(predicted, truth),
            "ndcg_at_5": ndcg_at_k(predicted, truth),
            "precision_at_1": precision_at_k(predicted, truth, k=1),
            "precision_at_3": precision_at_k(predicted, truth, k=3),
            "precision_at_5": precision_at_k(predicted, truth, k=5)}


def mean_defined(values):
    defined = [v for v in values if v is not None and math.isfinite(v)]
    return sum(defined) / len(defined) if defined else None


def _interval(values):
    ordered = sorted(values)
    return [ordered[int(p * (len(ordered) - 1))] for p in (0.025, 0.975)]


def bootstrap_queries(by_jd, *, iterations=2000, seed=7):
    """Resample whole JDs, preserving candidate pools and paired system comparisons.

    Four JDs give weak evidence about unseen queries. Do not interpret this as
    uncertainty about annotations, model training, or a wider population of CVs.
    """
    if iterations < 100:
        raise ValueError("Use at least 100 bootstrap iterations")
    groups = list(by_jd.values())
    systems = sorted(set.intersection(*(set(group) for group in groups))) if groups else []
    rng, result = random.Random(seed), {}
    for metric in ("ndcg_at_5", "spearman"):
        result[metric] = {}
        for system in systems:
            values = [g[system][metric] for g in groups]
            if any(v is None for v in values):
                result[metric][system] = {"status": "undefined_metric", "ci95": None}
                continue
            samples = [sum(values[rng.randrange(len(values))] for _ in values) / len(values)
                       for _ in range(iterations)]
            item = {"mean": mean_defined(values), "ci95": _interval(samples)}
            if system != "proposed" and "proposed" in systems and all(
                g["proposed"][metric] is not None for g in groups
            ):
                delta = [g["proposed"][metric] - g[system][metric] for g in groups]
                draws = [sum(delta[rng.randrange(len(delta))] for _ in delta) / len(delta)
                         for _ in range(iterations)]
                observed = abs(sum(delta))
                permutations = [abs(sum(sign * value for sign, value in zip(signs, delta)))
                                for signs in itertools.product((-1, 1), repeat=len(delta))]
                item.update({"proposed_minus_baseline": mean_defined(delta),
                             "paired_delta_ci95": _interval(draws),
                             "paired_query_sign_permutation_p": sum(
                                 value >= observed - 1e-12 for value in permutations
                             ) / len(permutations)})
            result[metric][system] = item
    return {"unit": "JD", "n_queries": len(groups), "seed": seed,
            "iterations": iterations, "metrics": result,
            "warning": f"Only {len(groups)} queries; intervals have limited generalizability."}
