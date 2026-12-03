"""Confere a identidade do dataset reconstruído e sua projeção pública."""
from avaliar import ROOT, reference, require, rows, sha

if __name__ == "__main__":
    path = ROOT / "instancias.jsonl"
    require(sha(path) == reference()["sha256_instancias"], "O dataset difere da edição oficial")
    full = rows(path)
    public = rows(ROOT / "dados/julgamentos.jsonl")
    require(full.keys() == public.keys() and all(
        all(full[q][k] == value for k, value in entry.items()) for q, entry in public.items()
    ), "A projeção de julgamentos diverge")
    print(f"{len(full)} instâncias verificadas. SHA-256 {sha(path)}")
