"""Tipos comuns.

Um *run* mapeia ``query_id -> [(doc_id, score), ...]`` ordenado do melhor para o pior.
Os *qrels* mapeiam ``query_id -> {doc_id: grau_de_relevância}``.
"""

from __future__ import annotations

Run = dict[str, list[tuple[str, float]]]
Qrels = dict[str, dict[str, int]]
