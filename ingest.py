"""Extrai os campos de origem usados pelo piloto. Execute com Python 3.10+."""
import argparse
import csv
import io
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent


def ufba(path):
    with zipfile.ZipFile(path) as archive:
        strings = ["".join(node.itertext()) for node in
                   ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))]
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet2.xml"))
        cells = {c.get("r"): strings[int(c.findtext("{*}v"))]
                 for c in sheet.findall(".//{*}c") if c.get("t") == "s"}
    if cells.get("M9") != "Perguntas relacionadas":
        raise ValueError("Aba de triagem incompatível com a edição do estudo")
    for row in range(11, 28):
        yield {"cell": f"M{row}", "text": cells[f"M{row}"], "section": cells[f"E{row}"]}


def complaints(stream):
    seen = set()
    for row in csv.DictReader(stream):
        text = row["reclamacao_labeled"].strip()
        if not text or text in seen:
            continue
        seen.add(text)
        yield {"source_id": row["ID"], "text": text}
        if len(seen) == 50:
            return
    raise ValueError("A entrada deve conter pelo menos 50 relatos distintos.")


def consumerbr(path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive, archive.open("ConsumerBR.csv") as raw:
            yield from complaints(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
    else:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            yield from complaints(stream)


def legal_br_sft(path):
    seen = set()
    with path.open() as stream:
        for line_no, line in enumerate(stream, 1):
            row = json.loads(line)
            meta = row["metadata"]
            if meta.get("dataset") != "CDC":
                continue
            article = str(meta.get("artigo_origem", ""))
            if not re.fullmatch(r"(?:Art\.?\s*)?\d+(?:-[A-Z])?[º°.]?", article, re.I):
                continue
            question = next(m["content"] for m in row["messages"] if m["role"] == "user")
            if re.search(r"\b(?:arts?\.?|artigos?)\s*\d", question, re.I) or question in seen:
                continue
            seen.add(question)
            yield {"line": line_no, "text": question, "article": article}
            if len(seen) == 50:
                return


EXTRACTORS = {"ufba": ufba, "consumerbr": consumerbr, "legal_br_sft": legal_br_sft}


if __name__ == "__main__":
    pars = argparse.ArgumentParser(description=__doc__)
    pars.add_argument("source", choices=EXTRACTORS)
    pars.add_argument("file", type=Path)
    args = pars.parse_args()
    rows = list(EXTRACTORS[args.source](args.file))
    if not rows:
        raise ValueError("Nenhuma linha selecionada")
    (ROOT / "snapshots").mkdir(exist_ok=True)
    (ROOT / "snapshots" / f"{args.source}.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
