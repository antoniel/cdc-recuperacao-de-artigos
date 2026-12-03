"""Recalcula as médias e a auditoria dos oito rankings congelados da UFBA."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from ir import metrics, runs

ROOT = Path(__file__).resolve().parent
NAMES = {
    "bm25": "BM25",
    "gemma2-card": "EmbeddingGemma 2",
    "minmax": "BM25 + Gemma min-max",
    "rrf60": "BM25 + Gemma RRF",
    "ufba-artigos": "Elasticsearch UFBA por artigo",
    "e5-100": "Qwen3-Reranker-4B · top 100 do RRF",
    "e5-131": "Qwen3-Reranker-4B · todos os 131 artigos",
    "subq-savant-1.4": "SubQ Savant 1.4 · CDC inteiro no contexto",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        if item["id"] in result:
            raise ValueError(f"ID duplicado em {path}: {item['id']}")
        result[item["id"]] = item
    return result


def reference():
    return json.loads((ROOT / "resultados/referencia.json").read_text())


def require(value, message):
    if not value:
        raise ValueError(message)


def load_official(entry, questions, judged, documents):
    path = ROOT / entry["fonte"]
    method = entry["metodo"]
    require(sha(path) == entry["sha256_ranking"], f"SHA-256 divergente: {path}")
    if method == "subq-savant-1.4":
        frozen = json.loads((ROOT / "protocolos/congelamento-savant.json").read_text())
        require(frozen["sha256_protocolo"] == sha(ROOT / "protocolos/savant.json")
                and frozen["sha256_previsoes"] == entry["sha256_ranking"]
                and frozen["consultas"] == len(questions), "Congelamento Savant divergente")
        predictions = json.loads(path.read_text())
        keys = {q: hashlib.sha256(("cdc-astra-v1/" + q).encode()).hexdigest()[:16] for q in questions}
        require(set(keys.values()) == predictions.keys(), "Cobertura Savant divergente")
        run = {q: [(doc, 10-i) for i, doc in enumerate(predictions[key])] for q, key in keys.items()}
    else:
        run = runs.read_run(path)
    if method == "ufba-artigos":
        require(run.keys() <= judged.keys() and len(run) == len(judged)-1, "Cobertura Elasticsearch divergente")
    else:
        require(run.keys() == questions.keys(), f"Cobertura divergente: {method}")
    depth = {"e5-100": 100, "subq-savant-1.4": 10}.get(method, len(documents))
    for qid, pairs in run.items():
        ids = [d for d, _ in pairs]
        require(len(ids) == len(set(ids)) and set(ids) <= documents.keys(), f"Artigos inválidos: {method}/{qid}")
        require(len(ids) <= 10 if method == "ufba-artigos" else len(ids) == depth, f"Profundidade: {method}/{qid}")
        require(all(math.isfinite(s) for _, s in pairs) and all(a[1] >= b[1] for a,b in zip(pairs,pairs[1:])),
                f"Escores inválidos: {method}/{qid}")
    return run


def measure(run, qrels):
    scores = {}
    for k in (1, 5, 10):
        per = metrics.per_query(run, qrels, k)
        scores.update({f"{m}@{k}": v for m,v in metrics.aggregate(per).items()})
        scores[f"hit@{k}"] = sum(v["mrr"] > 0 for v in per.values()) / len(per)
    return scores


def evaluate(out):
    ref = reference()
    corpus = ROOT / "dados/artigos.jsonl"
    labels = ROOT / "dados/julgamentos.jsonl"
    require(sha(corpus) == ref["sha256_artigos"], "Edição do CDC divergente")
    require(sha(labels) == ref["sha256_julgamentos"], "Julgamentos divergentes")
    questions, docs = rows(labels), rows(corpus)
    qrels = {q: dict.fromkeys(r["artigos_cdc"], 1) for q,r in questions.items() if r["artigos_cdc"]}
    require((len(questions),len(qrels),sum(map(len,qrels.values())),len(docs)) == (102,98,102,131),
            "População incompatível")
    require(all(rel.keys() <= docs.keys() for rel in qrels.values()), "Rótulo fora do corpus")
    audit = {q: dict(id=q, origem=questions[q]["source_ref"], relevantes=list(rel), top10={}) for q,rel in qrels.items()}
    board = []
    for entry in ref["ranking"]:
        method = entry["metodo"]
        run = load_official(entry, questions, qrels, docs)
        scores = measure(run, qrels)
        require(scores.keys() == entry["metricas"].keys() and all(
            math.isclose(s, entry["metricas"][k], rel_tol=0, abs_tol=1e-14) for k,s in scores.items()),
            f"Métricas divergentes: {method}")
        board.append({**entry, "metricas": scores})
        for q in audit:
            audit[q]["top10"][method] = run.get(q, [])[:10]
    board.sort(key=lambda r: -r["metricas"]["ndcg@10"])
    require(len(board) == 8 and {r["metodo"] for r in board} == NAMES.keys(), "Painel incompleto")
    out.mkdir(parents=True, exist_ok=True)
    (out / "leaderboard.json").write_text(json.dumps({**ref, "ranking": board}, ensure_ascii=False, indent=2)+"\n")
    (out / "por-pergunta.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in audit.values()))
    columns = ["ndcg@10","recall@1","recall@5","recall@10","hit@10","mrr@10","map@10"]
    table = ["| Método | " + " | ".join(columns) + " |", "|---|" + "---:|" * len(columns)]
    for r in board:
        cells = [f"{r['metricas'][k]:.4f}".replace(".",",") for k in columns]
        table.append("| " + " | ".join([NAMES[r["metodo"]], *cells]) + " |")
    print("\n".join(table))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, default=ROOT / "saida")
    evaluate(parser.parse_args().dir)
