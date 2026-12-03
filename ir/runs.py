"""Leitura e escrita de runs no formato TREC: ``qid Q0 docid rank score tag``.

Os campos são separados por TAB, porque há ids com espaço (Ulysses: "PL 1442/2011").
A leitura também aceita arquivos antigos separados por espaço: o docid é tudo entre
``Q0`` e os três últimos campos.
"""

from __future__ import annotations

from pathlib import Path

from .types import Run


def write_run(run: Run, path: str | Path, tag: str = "jau") -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for qid in sorted(run):
            for rank, (did, score) in enumerate(run[qid], start=1):
                f.write(f"{qid}\tQ0\t{did}\t{rank}\t{score:.8f}\t{tag}\n")


def read_run(path: str | Path) -> Run:
    run: Run = {}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if "\t" in line:
                parts = line.split("\t")
                if len(parts) < 6:
                    continue
                qid, did, score = parts[0], parts[2], parts[4]
            else:  # formato antigo, separado por espaço
                parts = line.split()
                if len(parts) < 6:
                    continue
                qid, did, score = parts[0], " ".join(parts[2:-3]), parts[-2]
            run.setdefault(qid, []).append((did, float(score)))
    # a ordem do arquivo já é a ordem de rank; preserva-a
    return run
