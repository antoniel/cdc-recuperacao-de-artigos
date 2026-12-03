"""NDCG@10, MRR@10, MAP@10 e Recall@10 por consulta (Python puro).

Convenções (equivalentes a pytrec_eval ``ndcg_cut`` / ``map_cut`` / ``recall``):
- NDCG: ganho linear no grau de relevância, desconto 1/log2(rank+1).
- MAP@k: soma de P@i nas posições relevantes dentro de k, dividida pelo total de relevantes R.
- Recall@k: relevantes recuperados em k / R.
- MRR@k: 1/rank do primeiro relevante dentro de k, senão 0.
Toda consulta com julgamento entra na média; se nenhum julgamento é positivo, todas as métricas
valem 0 (como pytrec_eval/BEIR, que o leaderboard do Juá usa).
"""

from __future__ import annotations

import math

from .types import Qrels, Run

METRICS = ("ndcg", "mrr", "map", "recall")


def _ranked(run_q: list[tuple[str, float]], k: int) -> list[str]:
    return [d for d, _ in run_q[:k]]


def query_metrics(ranked: list[str], rels: dict[str, int], k: int = 10) -> dict[str, float]:
    ranked = ranked[:k]
    n_rel = sum(1 for r in rels.values() if r > 0)
    dcg = sum(rels.get(d, 0) / math.log2(i + 2) for i, d in enumerate(ranked))
    ideal = sorted(rels.values(), reverse=True)[:k]
    idcg = sum(r / math.log2(i + 2) for i, r in enumerate(ideal))
    hits, ap, rr = 0, 0.0, 0.0
    for i, d in enumerate(ranked, start=1):
        if rels.get(d, 0) > 0:
            hits += 1
            ap += hits / i
            if rr == 0.0:
                rr = 1.0 / i
    return {
        "ndcg": dcg / idcg if idcg > 0 else 0.0,
        "mrr": rr,
        "map": ap / n_rel if n_rel else 0.0,
        "recall": hits / n_rel if n_rel else 0.0,
    }


def per_query(run: Run, qrels: Qrels, k: int = 10) -> dict[str, dict[str, float]]:
    return {
        qid: query_metrics(_ranked(run.get(qid, []), k), rels, k)
        for qid, rels in qrels.items()
    }


def aggregate(pq: dict[str, dict[str, float]]) -> dict[str, float]:
    n = len(pq) or 1
    return {m: sum(v[m] for v in pq.values()) / n for m in METRICS}
