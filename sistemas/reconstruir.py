"""Reproduz as etapas locais de geração dos rankings do estudo."""
import argparse
import json

from avaliar import ROOT, reference, require, rows, sha
from ir import runs


def lexical(questions, docs):
    from .lexical import bm25, fuse

    params = json.loads((ROOT / "protocolos/fusao.json").read_text())["bm25"]
    retrieve = bm25(docs, params)["recuperar"]
    dense = runs.read_run(ROOT / "rankings/gemma2-card.run")
    result = {key: {} for key in ("bm25", "minmax", "rrf60")}
    for q, query in questions.items():
        found = retrieve(None, query["texto"], None)
        scores = dict(found)
        ranked = [*found, *((d, 0.0) for d in docs if d not in scores)]
        result["bm25"][q] = ranked
        result["minmax"][q], result["rrf60"][q] = fuse(ranked, dense[q], docs)
    return result


def rerank():
    folder = ROOT / "protocolos/qwen"
    hashes = json.loads((folder / "sha256.json").read_text())
    for filename, expected in hashes.items():
        require(sha(folder / filename) == expected, f"Insumo Qwen divergente: {filename}")
    candidates = runs.read_run(folder / "rrf-131.run")
    scores = {}
    for line in (folder / "escores.jsonl").read_text().splitlines():
        row = json.loads(line)
        key = (row["q"], row["d"])
        require(key not in scores and 0 <= row["p_yes"] <= 1, "Probabilidade inválida ou par duplicado")
        scores[key] = row["p_yes"]
    require(len(scores) == 102*131, "Matriz incompleta")
    result = {}
    for depth in (100, 131):
        run = {}
        for q, pairs in candidates.items():
            values = [(d, scores[q,d]) for d, _ in pairs[:depth]]
            run[q] = sorted(values, key=lambda pair: -pair[1])
        result[f"e5-{depth}"] = run
    return result


def main(stage):
    if stage == "qwen":
        result = rerank()
    else:
        dataset = ROOT / "instancias.jsonl"
        require(sha(dataset) == reference()["sha256_instancias"], "Reconstrua o dataset oficial")
        questions = rows(dataset)
        docs = {key: row["texto"] for key,row in rows(ROOT / "dados/artigos.jsonl").items()}
        if stage == "lexical":
            result = lexical(questions, docs)
        else:
            from .ufba.busca import setup
            rank = setup(docs)
            result = {"ufba-artigos": {q: rank(row["texto"]) for q,row in questions.items() if row["artigos_cdc"]}}
    hashes = {r["metodo"]: r["sha256_ranking"] for r in reference()["ranking"]}
    for method, run in result.items():
        path = ROOT / "saida" / f"{method}.run"
        runs.write_run(run, path, tag=method)
        require(sha(path) == hashes[method], f"O ranking produzido divergiu: {method}")
        print(f"{method}: SHA-256 confirmado")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=("lexical", "qwen", "elasticsearch"))
    main(parser.parse_args().etapa)
