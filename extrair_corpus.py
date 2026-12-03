"""Extrai os artigos do snapshot oficial da Câmara, inclusive os vetados."""
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

DATA = Path(__file__).resolve().parent / "dados"


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = None
        self.paragraphs = []

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.parts = [] if dict(attrs).get("align") == "justify" else None
        elif tag == "br" and self.parts is not None:
            self.parts.append(" ")

    def handle_data(self, data):
        if self.parts is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.parts is not None:
            text = " ".join("".join(self.parts).split())
            if text:
                self.paragraphs.append(text)
            self.parts = None


def articles():
    raw = (DATA / "lei-8078.html").read_bytes()
    source = json.loads((DATA / "fonte.json").read_text(encoding="utf-8"))
    if hashlib.sha256(raw).hexdigest() != source["sha256_html"]:
        raise ValueError("O snapshot diverge da versão declarada em fonte.json")
    parser = Paragraphs()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    docs = {}
    article = None
    for text in parser.paragraphs:
        if text.startswith("Brasília, 11 de setembro de 1990"):
            break
        match = re.match(r"^Art\. (\d+(?:-[A-Z])?)(?=[º°.\s])", text)
        if match:
            article = match[1]
            if article in docs:
                raise ValueError(f"Artigo duplicado: {article}")
            docs[article] = []
        if article is not None:
            docs[article].append(text)
    else:
        raise ValueError("Fecho da lei ausente")
    if {str(i) for i in range(1, 120)} != {a for a in docs if "-" not in a}:
        raise ValueError("Sequência de artigos incompleta")
    return {a: "\n".join(parts) for a, parts in docs.items()}


if __name__ == "__main__":
    for docid, text in articles().items():
        print(json.dumps({"id": docid, "texto": text}, ensure_ascii=False))
