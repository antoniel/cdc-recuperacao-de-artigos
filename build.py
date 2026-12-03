"""Reconstrói o dataset parcial usando os recortes locais e o histórico de revisão."""
import hashlib
import json
import re
from collections import Counter

from ingest import ROOT

FONTES = json.loads((ROOT / "fontes.json").read_text())


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def instance(source, reference, text, labels, method, evidence, *, url=None, voz=None):
    fonte = FONTES[source]
    voz = fonte["voz"] if voz is None else voz
    if not isinstance(voz, str) or not voz.strip():
        raise ValueError("A instância precisa identificar a voz do texto")
    identity = reference + "\n" + text
    if voz != fonte["voz"]:
        identity += "\nvoz=" + voz
    digest = hashlib.sha256(identity.encode()).hexdigest()[:16]
    return dict(id=f"{source}-{digest}", source=source, source_url=url or fonte["origem"], source_ref=reference,
                tipo=fonte["tipo"], direcao=fonte["direcao"], voz=voz, texto=text, artigos_fonte=labels, artigos_cdc=labels, metodo_label=method,
                evidencia_label=evidence, revisoes=[])


def ufba_rows(cells):
    for cell in cells:
        heading = None
        labels = []
        for number, raw in enumerate(cell["text"].splitlines(), 1):
            line = raw.strip()
            heading_match = re.match(r"^Art\.?\s*(\d+(?:-[A-Z])?)(?: e (\d+))?", line)
            if heading_match:
                heading = line
                labels = [item for item in heading_match.groups() if item]
                continue
            if "?" not in line:
                continue
            text = re.sub(r"^(?:-\s*|(?:[IVX]+|\d+(?:(?:, | e )\d+)*)(?: e II)?\s*-\s*|PU:\s*)", "", line)
            yield instance("ufba", f"Artigos!{cell['cell']}:linha-{number}",
                           text, labels, "cabecalho_autor" if labels else "pendente",
                           heading or f"Seção {cell['section']}. Sem cabeçalho individual.")


def consumerbr_rows(records):
    for row in records:
        yield instance("consumerbr", row["source_id"], row["text"], [], "pendente",
                       "O registro de origem não identifica artigo do CDC.")


def legal_br_sft_rows(records):
    for row in records:
        article = re.search(r"\d+(?:-[A-Z])?", row["article"], re.I).group().upper()
        yield instance("legal_br_sft", f"linha-{row['line']}", row["text"], [article],
                       "metadado_fonte", "metadata.artigo_origem = " + row["article"])


def procon_rows(records):
    for row in records:
        fundamentos = row["fundamentos"]
        labels = list(dict.fromkeys(f["artigo"] for f in fundamentos))
        evidence = " ".join(f"Art. {f['artigo']}, {f['dispositivo']}. {f['local']}" for f in fundamentos)
        reference = f"{row['decisao']}/conduta-{row['conduta']}"
        item = instance("procon_mg", reference, row["resumo"], labels, "fundamento_decisao",
                        evidence, url=row["url"])
        item["fundamentos_fonte"] = fundamentos
        item["decisao_id"] = row["decisao"]
        yield item


# Cada adaptador recebe o recorte de uma fonte e emite instâncias normalizadas.
ADAPTERS = {
    "ufba": ufba_rows,
    "consumerbr": consumerbr_rows,
    "legal_br_sft": legal_br_sft_rows,
    "procon_mg": procon_rows,
}


def assemble():
    rows = []
    for source, config in FONTES.items():
        if config["ativa"]:
            snapshot = ROOT / "snapshots" / f"{source}.jsonl"
            rows.extend(ADAPTERS[source](read_rows(snapshot)))
    return rows


def build():
    rows = assemble()
    index = {row["id"]: row for row in rows}
    if len(index) != len(rows) or any(not row["texto"].strip() for row in rows):
        raise ValueError("ID duplicado ou texto vazio")
    for review in read_rows(ROOT / "revisoes.jsonl"):
        source = review["id"].split("-", 1)[0]
        if source in FONTES and not FONTES[source]["ativa"]:
            continue
        row = index[review["id"]]
        labels = review["artigos_cdc"]
        if not isinstance(labels, list) or len(set(labels)) != len(labels) or not all(
                re.fullmatch(r"[1-9]\d*(?:-[A-Z])?", label) for label in labels):
            raise ValueError(f"Lista de artigos inválida: {labels}")
        if not review["responsavel"].strip() or not review["justificativa"].strip():
            raise ValueError("Revisão precisa de responsável e justificativa")
        row["revisoes"].append(review)
        row["artigos_cdc"] = labels
        row["metodo_label"] = "revisao_manual"
        row["evidencia_label"] = review["justificativa"]
    target = ROOT / "instancias.jsonl"
    target.with_suffix(".tmp").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    target.with_suffix(".tmp").replace(target)
    print(dict(Counter((r["source"], r["metodo_label"]) for r in rows)))
    print(f"{len(rows)} instâncias; {sum(bool(r['artigos_cdc']) for r in rows)} com artigo; "
          f"{sum(len(r['artigos_cdc']) for r in rows)} pares.")


if __name__ == "__main__":
    build()
