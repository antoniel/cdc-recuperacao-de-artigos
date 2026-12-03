"""Reconstrói localmente os corpos das requisições e confere seus hashes."""
import hashlib
import json

from avaliar import ROOT, require, rows

MODEL = "subq-savant-1.4"
INSTRUCTION = 'Recupere os dez artigos do CDC mais relevantes para cada consulta, em ordem decrescente. Use somente o corpus e as consultas fornecidos. Responda com um objeto JSON de ID da consulta para lista de dez IDs distintos como strings.'


def payload(prefix, query, qid, docs):
    schema = {
        "type": "object",
        "required": [qid],
        "additionalProperties": False,
        "properties": {
            qid: {"type": "array", "items": {"type": "string", "enum": docs}}
        },
    }
    return {
        "model": MODEL,
        "reasoning_effort": "high",
        "max_tokens": 20000,
        "messages": [{"role": "user", "content": prefix + query}],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "cdc_ranking", "strict": True, "schema": schema},
        },
    }



def verify():
    protocol = json.loads((ROOT / "protocolos/savant.json").read_text())
    docs = rows(ROOT / "dados/artigos.jsonl")
    prefix = INSTRUCTION + "\n" + "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in docs.values())
    require(hashlib.sha256(prefix.encode()).hexdigest() == protocol["prefixo_sha256"], "Prefixo divergente")
    signatures = {}
    for qid, row in rows(ROOT / "instancias.jsonl").items():
        key = hashlib.sha256(("cdc-astra-v1/" + qid).encode()).hexdigest()[:16]
        query = json.dumps({"id": key, "texto": row["texto"]}, ensure_ascii=False)
        body = json.dumps(payload(prefix, query, key, list(docs)), ensure_ascii=False).encode()
        signatures[key] = hashlib.sha256(body).hexdigest()
    require(signatures == protocol["requests_sha256"], "Requisições divergentes")
    print(f"{len(signatures)} requisições reproduzidas localmente")


if __name__ == "__main__":
    verify()
