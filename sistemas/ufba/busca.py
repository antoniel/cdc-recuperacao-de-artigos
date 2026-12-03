"""Busca Elasticsearch com o pré-processamento e o filtro de artigos da UFBA."""
import json
import os
import subprocess
from functools import cache
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


HERE = Path(__file__).resolve().parent
BRIDGE = HERE / "consulta-ufba.cjs"


def js(payload):
    return json.loads(subprocess.check_output(["node", str(BRIDGE)], input=json.dumps(payload).encode()))


def setup(corpus):
    documents = corpus
    def es(path, data=None, method="GET"):
        base = "http://127.0.0.1:" + str(int(os.environ["CDC_ES_PORT"]))
        req = Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=60) as response:
            return json.load(response)

    @cache
    def index():
        if es("/")["version"]["number"] != "5.0.0":
            raise ValueError("Requer Elasticsearch 5.0.0")
        # O wrapper fornece um nó descartável exclusivo. Falha se o índice já existe.
        es("/cdc", b'{"settings":{"number_of_shards":5,"number_of_replicas":0}}', "PUT")
        bulk = []
        for key, content in documents.items():
            title = "cdc"
            doc_type = "artigo"
            bulk.extend([{"index": {"_type": doc_type, "_id": key}}, {"title": title, "content": content}])
        body = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in bulk).encode()
        reply = es("/cdc/_bulk?refresh=true", body, "POST")
        if reply["errors"] or es("/cdc/_count")["count"] != len(documents):
            raise ValueError("Indexação incompleta")

    def rank(query):
        index()
        keywords = js({"query": query})
        if not keywords:
            return []
        hits = es("/cdc/_search?" + urlencode({"q": ",".join(keywords), "size": 10}))["hits"]["hits"]
        return js(dict(keywords=keywords, hits=hits, historico=False))

    return rank
